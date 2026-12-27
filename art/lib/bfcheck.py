"""Validate exported files without Blender: python3 art/lib/bfcheck.py data/mesh/x.bfm data/anim/human.bfs data/anim/human.bfa ..."""
import sys, struct, numpy as np
def mesh(p):
    b = open(p, "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); assert mg == 0x334D4642, "bad magic"; b0 = struct.unpack_from("<8f", b, 28); sk = b[60:92].split(b"\0")[0].decode(); o = 92
    L = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl; S = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56].split(b"\0")[0].decode()) for i in range(ns)]; o += 56 * ns
    K = [b[o + 64 * i:o + 64 * i + 32].split(b"\0")[0].decode() for i in range(nk)]; o += 64 * nk
    V = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)], count=nv, offset=o); o += 32 * nv + 4 * nv + (8 * nv if fl & 1 else 0); I = np.frombuffer(b, "<u4", ni, o); o += 4 * ni
    assert o == len(b), f"size mismatch {o} vs {len(b)}"; assert I.max() < nv; assert np.isfinite(V["p"]).all() and np.isfinite(V["u0"]).all()
    print(f"{p}: ok verts {nv} tris/LOD {[sum(s[1] for s in S[a:a+n]) // 3 for a, n, _ in L]} size {np.round(np.array(b0[3:6]) - np.array(b0[:3]), 3)} skeleton '{sk}' lightmap_uv {bool(fl & 2)} mats {sorted(set(s[2] for s in S))} sockets {K}")
def skel(p):
    b = open(p, "rb").read(); mg, n = struct.unpack_from("<II", b, 0); assert mg == 0x31534642 and len(b) == 8 + n * 128, (len(b), n); names = [b[8 + 128 * i:40 + 128 * i].split(b"\0")[0].decode() for i in range(n)]; par = [struct.unpack_from("<i", b, 40 + 128 * i)[0] for i in range(n)]; assert all(q < i for i, q in enumerate(par)); print(f"{p}: ok {n} bones {names}")
def clips(p):
    b = open(p, "rb").read(); mg, n, nb = struct.unpack_from("<III", b, 0); assert mg == 0x31414642; R = [(b[12 + 52 * i:44 + 52 * i].split(b"\0")[0].decode(), *struct.unpack_from("<IfIIf", b, 44 + 52 * i)) for i in range(n)]; tot = sum(r[1] for r in R); assert len(b) == 12 + 52 * n + tot * nb * 20, "size mismatch"; print(f"{p}: ok {nb} bones; " + ", ".join(f"{r[0]}:{r[1]}f@{r[2]:.0f}{' loop' if r[3] & 1 else ''}" for r in R))
for p in sys.argv[1:]: (mesh if p.endswith(".bfm") else skel if p.endswith(".bfs") else clips)(p)
