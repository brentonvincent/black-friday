"""Reads the game's own files back (numpy only, works inside Blender too): meshes, skinning, materials. Everything is returned in Blender space (Z up, front +Y)."""
import json, os, struct, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_lib as al
ROOT = al.ROOT


def read_bfm(name, lod=0):
    b = open(os.path.join(ROOT, "data", "mesh", name + ".bfm"), "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); assert mg == 0x334D4642; skel = b[60:92].split(b"\0")[0].decode(); o = 92
    L = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl; S = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56].split(b"\0")[0].decode()) for i in range(ns)]; o += 56 * ns
    K = {b[o + 64 * i:o + 64 * i + 32].split(b"\0")[0].decode(): struct.unpack_from("<i3f4f", b, o + 64 * i + 32) for i in range(nk)}; o += 64 * nk
    V = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)], count=nv, offset=o); o += 32 * nv; X = np.frombuffer(b, "u1", nv * 4, o).reshape(nv, 4); o += 4 * nv
    J = W = None
    if fl & 1: s = np.frombuffer(b, "u1", nv * 8, o).reshape(nv, 8); J, W = s[:, :4], s[:, 4:] / 255.0; o += 8 * nv
    I = np.frombuffer(b, "<u4", ni, o); e = V["n"] / 32767.0; n = np.column_stack([e[:, 0], e[:, 1], 1 - np.abs(e).sum(1)]); neg = n[:, 2] < 0; a = (1 - np.abs(n[neg, 1])) * np.where(n[neg, 0] >= 0, 1, -1); c = (1 - np.abs(n[neg, 0])) * np.where(n[neg, 1] >= 0, 1, -1); n[neg, 0], n[neg, 1] = a, c; n /= np.linalg.norm(n, axis=1, keepdims=True)
    a, cnt, _ = L[min(lod, nl - 1)]; T, M, mats = [], [], []
    for k, (f, c, m) in enumerate(S[a:a + cnt]): T.append(I[f:f + c].reshape(-1, 3).astype(np.int64)); M += [k] * (c // 3); mats.append(m)
    return dict(name=name, skel=skel, v=V["p"] @ al.C3, n=n @ al.C3, uv=V["u0"].astype(float), t=np.concatenate(T), m=np.array(M), mats=mats, J=J, W=W, sockets=K, col=X)


def skeleton(name):
    """Bone names, parents, inverse bind matrices in Blender space."""
    names, par, inv = al.read_bfs(name); G = np.eye(4); G[:3, :3] = al.C3; return names, par, {k: np.linalg.inv(G) @ np.array(i).reshape(4, 4).T @ G for k, i in zip(names, inv)}


def skinned(ms, names, inv, world):
    """Linear blend skinning like the engine: bone world * inverse bind."""
    A = np.stack([world[n] @ inv[n] for n in names]); M = (A[ms["J"]] * ms["W"][:, :, None, None]).sum(1); v = np.einsum("nij,nj->ni", M[:, :3, :3], ms["v"]) + M[:, :3, 3]; n = np.einsum("nij,nj->ni", M[:, :3, :3], ms["n"]); return v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def socket(ms, name, names=None, world=None):
    """Socket matrix in model space (posed when world is given). Columns: right, forward, up."""
    b, x, y, z, *q = ms["sockets"][name]; G = np.eye(4); G[:3, :3] = al.C3; m = np.eye(4); m[:3, :3] = al.qmat(np.array(q)); m[:3, 3] = x, y, z; m = np.linalg.inv(G) @ m @ G
    if b >= 0 and names is not None: m = (world[names[b]] if world is not None else np.linalg.inv(skeleton(ms["skel"])[2][names[b]])) @ m
    return m


def pose(clips, clip, t):
    """World matrices at time t, additive clips on top of the first idle key."""
    c = clips[clip]; n = len(c["world"]) - 1; f = t * c["fps"]; f = f % n if c["loop"] else min(max(f, 0), n); i = min(int(f), max(n - 1, 0)); w = f - i; A = c["world"][i]; B = c["world"][min(i + 1, n)]; out = {}
    for k in A:
        q0, q1 = al.quat(A[k][:3, :3]), al.quat(B[k][:3, :3]); q1 = -q1 if q0 @ q1 < 0 else q1; m = np.eye(4); m[:3, :3] = al.qmat(q0 * (1 - w) + q1 * w); m[:3, 3] = A[k][:3, 3] * (1 - w) + B[k][:3, 3] * w; out[k] = m
    return out


def materials():
    """All material definitions, merged like the engine does."""
    r = {}; d = os.path.join(ROOT, "data", "materials")
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"):
            try: r |= json.load(open(os.path.join(d, f)))
            except ValueError: print("cannot read", f)
    return r
