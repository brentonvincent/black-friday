"""Black Friday - puts the first-person arms together and writes data/mesh/fp_arms.bfm, data/anim/fparms.bfs, data/anim/fparms.bfa.
Run: ~/gen3d/.venv/bin/python -B art/fparms/build.py          (a minute; afterwards paint.py for the textures)
layout.npz in build/art_fparms is what paint.py needs: the right glove and the right sleeve with their texture coordinates."""
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from work import WORK
import rig as R, shape as S, hand as H, sleeve as SL, bfwrite as BW, glove as GL
LOOKS = 4                                                            # four pairs of clothes on the same triangles; the game shows one (DrawItem::submesh_mask)
smooth = lambda t: (lambda x: x * x * (3 - 2 * x))(np.clip(t, 0, 1))


def hand_weights(P, Q, C):
    """Which bones each point of the glove follows. Every joint has a helper bone with half of the bend, so a point goes bone -> helper -> next bone and nothing collapses."""
    names = ["forearm_end", "wrist_k"] + [n for n, _, _ in R.bones()]; ix = {n: i for i, n in enumerate(names)}; B = {n: m for n, _, m in R.bones()}; W = np.zeros((len(P), len(names)))
    chart = np.full(len(P), "", object)
    for c, q in zip(C, Q):
        for i in q:
            if c in R.FINGERS or c == "thumb": chart[i] = c
    def joint(p, at, d0, d1, half): d = R.unit(d0 + d1); return np.clip((p - at) @ d / half, -1, 1)
    def add(sel, bone, w): W[sel, ix[bone]] += w
    heads = np.array([R.FINGER[f]["at"][0] for f in R.FINGERS]); remain = np.ones(len(P))
    # thumb first: how much a point belongs to its base bone
    m1 = B["thumb_01"]; a = m1[:3, 3]; b = a - m1[:3, 2] * R.THUMB["len"][0]
    def seg(p, a, b): d = b - a; t = np.clip((p - a) @ d / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1)
    dt = seg(P, a + (b - a) * .12, b); roots = {"index": (-15.5, 1.5, -16.0), "middle": (-5.0, 3.0, -14.0), "ring": (7.0, 1.5, -14.0), "pinky": (16.5, -2.0, -16.0)}; dh = np.min([seg(P, np.array(roots[f]), np.array(R.FINGER[f]["at"])) for f in R.FINGERS] + [seg(P, np.array([0, -1, 0.0]), np.array([0, -1, 60.0]))], axis=0)
    wt = smooth(.5 + (dh - dt) / 34); wt[(chart == "thumb")] = np.maximum(wt[chart == "thumb"], smooth(.55 + (dh - dt)[chart == "thumb"] / 20)); wt *= smooth((8 - P[:, 2]) / 22)
    wt[np.isin(chart, R.FINGERS)] = 0; mcp = B["thumb_02"][:3, 3]; far = np.clip((P - a) @ -m1[:3, 2], 0, None); own = chart == "thumb"
    add(slice(None), "thumb_k1", 0); half = 1 - np.abs(2 * wt - 1); full = np.maximum(0, 2 * wt - 1); none = np.maximum(0, 1 - 2 * wt)
    s2 = joint(P, B["thumb_02"][:3, 3], -m1[:3, 2], -B["thumb_02"][:3, 2], 13.0); s3 = joint(P, B["thumb_03"][:3, 3], -B["thumb_02"][:3, 2], -B["thumb_03"][:3, 2], 11.0); s2 = np.where(own, s2, -1); s3 = np.where(own, s3, -1)
    W[:, ix["thumb_k1"]] += half; W[:, ix["thumb_01"]] += full * np.maximum(0, -s2) * (s2 < 0); W[:, ix["thumb_k2"]] += full * (1 - np.abs(s2)); g = full * np.maximum(0, s2); W[:, ix["thumb_02"]] += g * np.maximum(0, -s3); W[:, ix["thumb_k3"]] += g * (1 - np.abs(s3)); W[:, ix["thumb_03"]] += g * np.maximum(0, s3)
    remain = none
    # fingers
    x = P[:, 0]; hat = np.zeros((len(P), 4))
    for i in range(4):
        lo = heads[i - 1] if i else -1e9; hi = heads[i + 1] if i < 3 else 1e9; hat[:, i] = np.where(x < heads[i], np.clip((x - lo) / (heads[i] - lo), 0, 1), np.clip((hi - x) / (hi - heads[i]), 0, 1))
    hat = smooth(hat); hat /= hat.sum(1, keepdims=True); handw = np.zeros(len(P))
    for i, f in enumerate(R.FINGERS):
        d = R.FINGER[f]; M = [B[f"{f}_0{k + 1}"] for k in range(3)]; base = R.rot((0, 1, 0), -d["spread"]); along = (P - np.array(d["at"])) @ -base[:, 2]; L = hat[:, i].copy(); mine = chart == f; L = np.where(mine, np.maximum(L, smooth((along - .5 * sum(R.WEB[f]) + 2) / 9)), L); other = np.isin(chart, [g for g in R.FINGERS if g != f]); L = np.where(other, L * (1 - smooth((along - .5 * sum(R.WEB[f]) + 2) / 9)), L); hat[:, i] = L
    hat /= np.maximum(hat.sum(1, keepdims=True), 1e-9)
    for i, f in enumerate(R.FINGERS):
        d = R.FINGER[f]; M = [B[f"{f}_0{k + 1}"] for k in range(3)]; base = R.rot((0, 1, 0), -d["spread"]); L = hat[:, i] * remain
        s1 = joint(P, M[0][:3, 3], -base[:, 2], -M[0][:3, 2], 17.0); s2 = joint(P, M[1][:3, 3], -M[0][:3, 2], -M[1][:3, 2], d["r"][1] * .95); s3 = joint(P, M[2][:3, 3], -M[1][:3, 2], -M[2][:3, 2], d["r"][2] * .85)
        handw += L * np.maximum(0, -s1); W[:, ix[f"{f}_k1"]] += L * (1 - np.abs(s1)); g = L * np.maximum(0, s1); W[:, ix[f"{f}_01"]] += g * np.maximum(0, -s2); W[:, ix[f"{f}_k2"]] += g * (1 - np.abs(s2)); g = g * np.maximum(0, s2); W[:, ix[f"{f}_02"]] += g * np.maximum(0, -s3); W[:, ix[f"{f}_k3"]] += g * (1 - np.abs(s3)); W[:, ix[f"{f}_03"]] += g * np.maximum(0, s3)
    # wrist: glove cuff rides on the end of the forearm
    s = np.clip((P[:, 2] - 1) / 19, -1, 1); W[:, ix["hand"]] += handw * np.maximum(0, -s); W[:, ix["wrist_k"]] += handw * (1 - np.abs(s)); W[:, ix["forearm_end"]] += handw * np.maximum(0, s)
    # soften inside the palm and the web only
    n = len(P); from scipy import sparse
    e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); A = sparse.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel()
    soft = np.where(np.isin(chart, R.FINGERS + ["thumb"]), 0, 1.0) * smooth((10 - P[:, 2]) / 10); ring = (A @ soft) / deg; soft = np.maximum(soft, ring * .7)
    for _ in range(7): W += .5 * soft[:, None] * (A @ W / deg[:, None] - W)
    return names, W


def top4(names, W, side, index):
    o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w = np.where(w < .012, 0, w); w /= w.sum(1, keepdims=True); ids = np.array([index[f"{n}_{side}"] for n in names]); return ids[o].astype(np.uint8), w


def sleeve_mesh():
    """Game mesh on the settled cloth: 40 columns, rows closer together at the hem. A small turned-in edge so that nobody looks into nothing."""
    X = SL.load(); nv, nu = X.shape[:2]; from scipy.ndimage import gaussian_filter
    G = np.stack([gaussian_filter(X[..., k], (2.2, 1.5), mode=("nearest", "wrap")) for k in range(3)], -1); G[:10] = X[:10]
    rows = np.unique(np.round(np.r_[0, 4, 9, 14, np.linspace(21, nv - 1, 47)]).astype(int)); NC = 40; cu = np.arange(NC) * nu / NC
    P = []; uvr = []
    for r in rows: c0 = np.floor(cu).astype(int); f = (cu - c0)[:, None]; P.append(G[r, c0] * (1 - f) + G[r, (c0 + 1) % nu] * f); uvr.append(r / (nv - 1))
    P = np.array(P); inner = P[0] * [.93, .93, 1] + [0, 0, 1.0]; deep = P[0] * [.90, .90, 1] + [0, 0, 26.0]; P = np.concatenate([[deep], [inner], P]); v = np.r_[-.055, -.004, uvr]
    n = len(P); Q = np.array([[i + j * NC, i + (j + 1) * NC, (i + 1) % NC + (j + 1) * NC, (i + 1) % NC + j * NC] for j in range(n - 1) for i in range(NC)])
    uq = np.array([[[i / NC, v[j]], [i / NC, v[j + 1]], [(i + 1) / NC, v[j + 1]], [(i + 1) / NC, v[j]]] for j in range(n - 1) for i in range(NC)]); PP = P.reshape(-1, 3)
    a = np.cross(PP[Q[:, 2]] - PP[Q[:, 0]], PP[Q[:, 3]] - PP[Q[:, 1]]); c = PP[Q].mean(1) * [1, 1, 0]; out = (a * c).sum(1); body = np.repeat(np.arange(n - 1) >= 2, NC)
    if out[body].sum() < 0: Q = Q[:, ::-1]; uq = uq[:, ::-1]
    uv = np.stack([uq[..., 0], (uq[..., 1] + .06) / 1.06], -1)
    return PP, Q, uv, rows


def sleeve_weights(P):
    names = ["upperarm", "elbow_k", "forearm", "forearm_twist", "forearm_end"]; z = P[:, 2]; W = np.zeros((len(P), 5)); e = R.FOREARM; s = np.clip((z - e) / 46, -1, 1); up = np.maximum(0, s); mid = 1 - np.abs(s); low = np.maximum(0, -s)
    W[:, 0] = up; W[:, 1] = mid; t = np.clip((e - z) / e, 0, 1); a = e * .55 / e                  # share of the roll: 0 at the elbow, half in the middle, all at the hem
    k = np.clip((t - .10) / (a - .10), 0, 1); m = np.clip((t - a) / (.93 - a), 0, 1); W[:, 2] = low * (1 - k); W[:, 3] = low * k * (1 - m); W[:, 4] = low * m; return names, W


def mirror(p): return p * np.array([-1.0, 1, 1])

def main():
    bones = R.skeleton(); index = {n: i for i, (n, _, _) in enumerate(bones)}; h = GL.hand(); P, Q, C = h["P"], h["Q"], h["C"]; N = H.normals(P, Q); uv = GL.unwrap(P, Q, C)
    names, W = hand_weights(P, Q, C); SP, SQ, suv, srows = sleeve_mesh(); SN = H.normals(SP, SQ); snames, SW = sleeve_weights(SP); ao, wear = GL.vertex_info(P, N, C)
    np.savez(f"{WORK}/layout.npz", P=P, Q=Q, C=C.astype(str), N=N, uv=uv, W=W, names=np.array(names), SP=SP, SQ=SQ, suv=suv, SN=SN, srows=srows)
    parts = []
    for side, sx in (("l", -1.0), ("r", 1.0)):
        for (p, q, n, u, nm, w, col, mat) in ((P, Q, N, uv, names, W, np.stack([ao, wear, np.zeros(len(P))], 1), "fp_glove"), (SP, SQ, SN, suv, snames, SW, np.stack([np.ones(len(SP)), np.zeros(len(SP)), np.ones(len(SP)) * .4], 1), "fp_sleeve")):
            T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); U = u if u.shape[1] == 3 else np.concatenate([u[:, [0, 1, 2]], u[:, [0, 2, 3]]]); p2, n2 = p, n
            if side == "l": p2, n2 = mirror(p), mirror(n); T = T[:, ::-1]; U = U[:, ::-1]
            j, ww = top4(nm, w, side, index); parts.append(dict(P=p2 * 1e-3 + [sx * .18, 0, 0], N=n2, F=T, uv=U, J=j, W=ww, col=col, mats=[f"{mat}_{k}" for k in range(LOOKS)]))
    BW.skeleton("fparms", bones); BW.mesh("fp_arms", [(1e9, parts)], "fparms"); clips(bones)
    print("triangles", 2 * (len(Q) + len(SQ)) * 2)


def clips(bones):
    """The named hand poses of docs/ASSETS.md out of the solved grasps (data/viewmodel/grasps.json), one frame each."""
    p = os.path.join(BW.DATA, "viewmodel", "grasps.json"); out = [("rest", [{}])]; loc_parent = {n: q for n, q, _ in bones}; X = np.diag([-1.0, 1, 1, 1])
    if os.path.exists(p):
        G = json.load(open(p))
        for name, g in sorted(G.get("clips", {}).items()):
            g = G["grasps"].get(g) if isinstance(g, str) else g
            if not g: continue
            side = name[-1]; M = R.pose(R.unpack(g["q"])); fr = {}
            for n, m in M.items():
                if n == "hand": continue
                q = loc_parent[f"{n}_{side}"][:-2]; a, b = M[q], m
                if side == "l": a, b = X @ a @ X, X @ b @ X
                l = np.linalg.inv(a) @ b; l[:3, 3] *= 1e-3; fr[f"{n}_{side}"] = l
            out.append((name, [fr]))
    BW.clips("fparms", bones, out)


if __name__ == "__main__": clips(R.skeleton()) if sys.argv[1:] == ["clips"] else main()
