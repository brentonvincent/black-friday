"""Black Friday - reference skin weights of the base person. Plain numpy; works in Blender and outside.

Weights are a smooth function of the bind-pose position, evaluated on the closed body surface (base_sdf.py part "body") and then diffused along that surface.
Everything a person wears copies its weights from there (`Carrier.at(points)`), so shirt, trousers, vests and packs bend together and layers do not cut through each other.
Gear artists:  from base_weights import Carrier, apply;  apply(obj, armature, Carrier.load())            (rigid things: apply_rigid(obj, armature, "head"))
Finished meshes without between_legs():  base_weights.py seat data/mesh/fit_*.bfm [--out folder]
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_rig as R

IX = {n: i for i, n in enumerate(R.NAMES)}
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "base_src", "body_weights.npz")


def _ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _blend(d, r):
    """0 on the parent side, 1 on the child side of a joint; r = half width of the blend."""
    return _ss((d + r) / (2 * r))


def _seg_dist(p, a, b):
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1), t


def analytic(P):
    """(N,3) bind-pose points -> (N, bones) weights."""
    P = np.asarray(P, float); N = len(P); W = np.zeros((N, len(R.NAMES)))
    H = R.HEAD; n = R._n
    x, y, z = P.T
    # ---- trunk by height, tilted a little so that the front bends lower than the back
    zz = z - 0.10 * y
    rows = [("pelvis", None, 0), ("spine_01", 1.055, .055), ("spine_02", 1.180, .060), ("spine_03", 1.300, .065), ("neck", 1.505, .040), ("head", 1.612, .032)]
    trunk = np.zeros((N, len(rows))); rest = np.ones(N)
    for k in range(len(rows) - 1, 0, -1):
        zr = z + 0.45 * (y + .01) if rows[k][0] == "head" else (z + .25 * y if rows[k][0] == "neck" else zz)      # jaw belongs to the head, nape to the neck
        a = _blend(zr - rows[k][1], rows[k][2]); trunk[:, k] = rest * a; rest = rest * (1 - a)
    trunk[:, 0] = rest
    for k, (b, _, _) in enumerate(rows): W[:, IX[b]] = trunk[:, k]
    for s, sx in (("r", 1.0), ("l", -1.0)):
        Q = P * (sx, 1, 1)                                 # work on the right side
        S, E, Wr = H["upperarm_r"], H["forearm_r"], H["hand_r"]
        # ---- clavicle: top of the shoulder between neck and arm
        side = _ss((Q[:, 0] - .035) / .095) * _ss((Q[:, 2] - 1.335) / .10) * (1 - _ss((Q[:, 2] - 1.50) / .05) * (1 - _ss((Q[:, 0] - .06) / .05)))
        clav = .62 * side
        # ---- arm: past the shoulder plane and close to the arm axis
        d1, _ = _seg_dist(Q, S, E); d2, _ = _seg_dist(Q, E, Wr); d3, _ = _seg_dist(Q, Wr, H["fingers_r"] + R.HAND_DIR * .12); da = np.minimum(np.minimum(d1, d2), d3)
        plane = (Q - (S + np.array((-.006, 0, -.004)))) @ n((.93, 0, -.37))
        arm = _blend(plane, .062) * (1 - _ss((da - .088) / .050)); arm = np.maximum(arm, _ss((Q[:, 0] - .235) / .03))
        W *= (1 - arm)[:, None]; tr3 = W[:, IX["spine_03"]] + W[:, IX["spine_02"]] * .5
        c = clav * tr3; W[:, IX["spine_03"]] -= clav * W[:, IX["spine_03"]]; W[:, IX["spine_02"]] -= .5 * clav * W[:, IX["spine_02"]]; W[:, IX[f"clavicle_{s}"]] += c
        dirs = {"ua": n(E - S), "fa": n(Wr - E), "ha": R.HAND_DIR}
        el = _blend((Q - E) @ n(dirs["ua"] + dirs["fa"]) - .10 * ((Q - E) @ np.array((0, 1.0, 0))), .052)
        wr = _blend((Q - Wr) @ n(dirs["fa"] + dirs["ha"]) - .002, .026)
        ha = arm * el * wr
        W[:, IX[f"upperarm_{s}"]] += arm * (1 - el); W[:, IX[f"forearm_{s}"]] += arm * el * (1 - wr)
        # ---- hand: fingers past the knuckle row, thumb around its own chain
        L = Q - Wr; al, th, pa = L @ R.HAND_DIR, L @ R.HAND_THUMB, L @ R.HAND_PALM
        T0, T1 = H["thumb_r"], R.TAIL["thumb_r"] + R.THUMB_DIR * .02
        dt, tt = _seg_dist(Q, T0, T1); kn = .0935 - .10 * np.maximum(0, -th)                         # the knuckle row runs back toward the little finger
        fing = _blend(al + .55 * pa - kn, .0105)
        t_ax = n(T1 - T0); tb = _blend((Q - T0) @ t_ax - .012, .014) * (1 - _ss((dt - .0195) / .010)) * _ss((th - .012) / .012) * (1 - _ss((al - .150) / .01))
        near_index = _ss((al - .088) / .010) * (1 - _ss((th - .040) / .006)); tb = tb * (1 - near_index)
        fing = fing * (1 - tb)
        W[:, IX[f"thumb_{s}"]] += ha * tb; W[:, IX[f"fingers_{s}"]] += ha * fing; W[:, IX[f"hand_{s}"]] += ha * (1 - tb - fing).clip(0)
        # ---- leg
        Hp, K, A, B = H["thigh_r"], H["calf_r"], H["foot_r"], H["toe_r"]
        across = _ss((Q[:, 0] + .030) / .060)                                                        # which leg, soft at the crotch
        hip = _blend(-(Q[:, 2] - .925) * .92 + (Q[:, 0] - .09) * .28 + .30 * np.maximum(0, Q[:, 1]) - .10 * np.maximum(0, -Q[:, 1]), .078)
        leg = hip * across * (1 - _ss((Q[:, 0] - .235) / .03)) * (Q[:, 2] < 1.05)
        leg = np.where(Q[:, 2] < .80, np.where(Q[:, 0] > 0, 1.0, 0.0), leg)
        pel = W[:, IX["pelvis"]] + W[:, IX["spine_01"]]; k = leg * pel
        W[:, IX["pelvis"]] *= (1 - leg); W[:, IX["spine_01"]] *= (1 - leg)
        kd = n(n(K - Hp) + n(A - K)); kn_ = _blend((Q - K) @ kd + .16 * ((Q - K) @ np.array((0, 1.0, 0))), .062)
        an = _blend(-(Q[:, 2] - .118) + .12 * (Q[:, 1] + .03), .034)
        ft = n((B - A) * (1, 1, 0)); toe = _blend((Q - B) @ ft - .002, .022) * (Q[:, 2] < .13)
        W[:, IX[f"thigh_{s}"]] += k * (1 - kn_); W[:, IX[f"calf_{s}"]] += k * kn_ * (1 - an); W[:, IX[f"foot_{s}"]] += k * kn_ * an * (1 - toe); W[:, IX[f"toe_{s}"]] += k * kn_ * an * toe
    W = W.clip(0); return W / W.sum(1, keepdims=True).clip(1e-9)


def diffuse(W, F, iters, lam=.6):
    """Smooth weights along the surface."""
    import scipy.sparse as sp
    n = len(W); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); A.data[:] = 1; D = sp.diags(1 / np.asarray(A.sum(1)).ravel().clip(1)); M = D @ A
    for _ in range(iters): W = (1 - lam) * W + lam * (M @ W)
    return W


SEAT = (.158, .180, .210, .844, 1.95, .604, .853)                                                    # half width in front and behind, how far down, height of the seam, roundness, share of the pelvis at the seam, where it ends on top


def seat(P):
    """Share of the thighs' weight that goes to the pelvis between the legs, for points of the skin."""
    x, y, z = np.asarray(P, float).T; wf, wb, down, seam, p, a, top = SEAT; w = wf + (wb - wf) * _ss((.03 - y) / .06)
    return a * (1 - _ss(((np.abs(x) / w) ** p + (np.clip(seam - z, 0, None) / down) ** p) ** (1 / p))) * (1 - _ss((z - top) / .06))


def between_legs(k, W):
    """Between the legs most of the cloth goes with the pelvis. With the two thighs alone the seam was torn apart in every step and the weave drew long streaks. The numbers of SEAT come from a search over 20 poses for the least stretch and squeeze of the trousers."""
    W = np.array(W, float); T = [IX["thigh_l"], IX["thigh_r"]]; W[:, IX["pelvis"]] += k * W[:, T].sum(1); W[:, T] *= (1 - k)[:, None]; return W


class Carrier:
    def __init__(s, V, W): s.V, s.W, s._t = np.asarray(V, float), np.asarray(W, float), None

    @staticmethod
    def build(V, F):
        """Closed body surface -> carrier (needs scipy)."""
        W = analytic(V); hand = np.abs(V[:, 0]) > .565
        W1 = diffuse(W, F, 14); W2 = diffuse(W, F, 2)                                               # fingers must stay separate, the rest may be softer
        W = np.where(hand[:, None], W2, W1); return Carrier(V, W / W.sum(1, keepdims=True))

    def save(s, path=CACHE):
        os.makedirs(os.path.dirname(path), exist_ok=True); np.savez_compressed(path, V=s.V.astype(np.float32), W=(s.W * 65535).round().astype(np.uint16))

    @staticmethod
    def load(path=CACHE, legs=True):
        """legs=False: without between_legs(). Only for base_build.low_mesh(): its triangles, and with them the baked textures, stay as they are."""
        d = np.load(path); W = d["W"].astype(float) / 65535; return Carrier(d["V"], between_legs(seat(d["V"]), W) if legs else W)

    def at(s, P, k=6):
        """Weights for any points near the body: distance weighted average of the closest surface points."""
        P = np.asarray(P, float); out = np.empty((len(P), s.W.shape[1]))
        try:
            from scipy.spatial import cKDTree
            if s._t is None: s._t = cKDTree(s.V)
            d, i = s._t.query(P, k=k)
        except ImportError:
            from mathutils import kdtree
            if s._t is None:
                s._t = kdtree.KDTree(len(s.V))
                for j, v in enumerate(s.V): s._t.insert(v, j)
                s._t.balance()
            d, i = np.empty((len(P), k)), np.empty((len(P), k), int)
            for a, p in enumerate(P):
                for b, (_, j, dd) in enumerate(s._t.find_n(p, k)): d[a, b], i[a, b] = dd, j
        w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); out = (s.W[i] * w[..., None]).sum(1)
        return out / out.sum(1, keepdims=True)


def four(W):
    """Keep the four strongest bones, renormalize."""
    W = W.copy(); order = np.argsort(-W, 1); W[np.arange(len(W))[:, None], order[:, 4:]] = 0; W[W < .004] = 0
    return W / W.sum(1, keepdims=True)


def save_poses(path=os.path.join(os.path.dirname(CACHE), "poses.npz")):
    """What the person mostly does, as skinning matrices: base_build.low_mesh() spends its triangles where the clothes bend in these poses. Needs the finished clips (data/anim)."""
    import anim_view as A
    L = [("idle_rifle", .5, 1.), ("aim_rifle", .5, 1.5), ("walk_f", .25, .5), ("run_f", .1, .75), ("run_f", .45, .75), ("crouch_idle", .5, .75)]; K = []
    for clip, t, _ in L: F = A.clip_from_file(clip)[0]; M = F[min(int(round(t * 30)), len(F) - 1)]; K.append([M[n] @ np.linalg.inv(R.REST[n]) for n in R.NAMES])
    np.savez(path, K=np.array(K), w=np.array([w for _, _, w in L])); print("poses written", np.array(K).shape)


def seat_file(path, out=None):
    """between_legs() for a finished mesh (data/mesh/*.bfm with the human skeleton) that was exported before it existed. Changes nothing but weights, and nothing at all in a file that has it already. Pieces that move as one (plates, pouches, holsters) stay as they are."""
    import struct
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    b = bytearray(open(path, "rb").read()); magic, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); name = os.path.basename(path); o = 92 + 12 * nl + 56 * ns + 64 * nk; assert magic == 0x334D4642, f"{name} is no mesh"
    if not fl & 1 or b[60:92].split(b"\0")[0] != b"human": print(f"{name}: not a person"); return 0
    P = np.frombuffer(b, "<f4", nv * 8, o).reshape(-1, 8)[:, :3].astype(float); P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); J = np.frombuffer(b, "u1", 8 * nv, o + 36 * nv).reshape(-1, 8).copy(); I = np.frombuffer(b, "<u4", ni, o + 44 * nv).reshape(-1, 3).astype(np.int64)
    r = open(os.path.join(os.path.dirname(CACHE), "..", "..", "..", "data", "anim", "human.bfs"), "rb").read(); file = [r[8 + 128 * i:40 + 128 * i].split(b"\0")[0].decode() for i in range(struct.unpack_from("<I", r, 4)[0])]; at = np.array([IX[n] for n in file]); back = np.argsort(at)
    W = np.zeros((nv, len(IX))); [np.add.at(W, (np.arange(nv), at[J[:, j]]), J[:, 4 + j] / 255.) for j in range(4)]
    _, one = np.unique(np.round(P * 1e4).astype(np.int64), axis=0, return_inverse=True); one = one.reshape(-1); F = one[I]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); n = one.max() + 1; piece = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1][one]      # points in the same place hang together, also over a border of the UV map
    lo, hi = np.full((piece.max() + 1, len(IX)), 9.), np.full((piece.max() + 1, len(IX)), -9.); np.minimum.at(lo, piece, W); np.maximum.at(hi, piece, W); soft = ((hi - lo).max(1) > .02)[piece]
    seam = soft & (np.abs(P[:, 0]) < .02) & (np.abs(P[:, 2] - .815) < .03) & (W[:, [IX["thigh_l"], IX["thigh_r"]]].sum(1) + W[:, IX["pelvis"]] > .9)
    if not seam.any(): print(f"{name}: no trousers found"); return 0
    a, c = Carrier.load(legs=False), Carrier.load(); was, now = (np.median(np.abs(four(q.at(P[seam])) - W[seam]).sum(1)) for q in (a, c))      # closer to the weights before the change, or after it? (Straps and pads at the seam make the pelvis alone a bad sign.)
    if now < was: print(f"{name}: has it already"); return 0
    k = seat(a.V); k = Carrier(a.V, np.c_[k, 1 - k]).at(P)[:, 0]; N = four(between_legs(k, W)); same = np.abs(four(a.at(P)) - W).max(1) < .02; N[same] = four(c.at(P[same]))      # what has the usual weights gets exactly what a new export would give it
    ch = np.nonzero(soft & (k > .002) & (np.abs(N - W).max(1) > .006))[0]
    for i in ch:
        j = np.argsort(-N[i])[:4]; w = np.floor(N[i, j] * 255).astype(int); w[np.argsort(-(N[i, j] * 255 - w))[:255 - w.sum()]] += 1; J[i, :4] = np.where(w > 0, back[j], 0); J[i, 4:] = w
    b[o + 36 * nv:o + 44 * nv] = J.tobytes(); f = os.path.join(out, name) if out else path; open(f + ".tmp", "wb").write(b); os.replace(f + ".tmp", f); print(f"{name}: {len(ch)} of {nv} points changed"); return len(ch)


# ---------------------------------------------------------------- Blender helpers
def set_groups(ob, W):
    for n in R.NAMES:
        if n not in ob.vertex_groups: ob.vertex_groups.new(name=n)
    for bi, n in enumerate(R.NAMES):
        vg = ob.vertex_groups[n]
        for v in np.nonzero(W[:, bi] > 0)[0]: vg.add([int(v)], float(W[v, bi]), "REPLACE")


def bind(ob, arm):
    if not any(m.type == "ARMATURE" for m in ob.modifiers): m = ob.modifiers.new("arm", "ARMATURE"); m.object = arm
    ob.parent = arm


def apply(ob, arm, carrier=None):
    """Bind a mesh object (in bind pose, object transform applied) to the skeleton with the reference weights."""
    c = carrier or Carrier.load(); P = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", P); set_groups(ob, four(c.at(P.reshape(-1, 3)))); bind(ob, arm)


def apply_rigid(ob, arm, bone):
    W = np.zeros((len(ob.data.vertices), len(R.NAMES))); W[:, IX[bone]] = 1; set_groups(ob, W); bind(ob, arm)


if __name__ == "__main__" and sys.argv[1] == "poses": save_poses()
elif __name__ == "__main__" and sys.argv[1] == "seat":                                              # base_weights.py seat <meshes ...> [--out folder]
    a = sys.argv[2:]; to = a[a.index("--out") + 1] if "--out" in a else None; [seat_file(f, to) for f in (a[:a.index("--out")] if to else a)]
elif __name__ == "__main__":                                                                        # base_weights.py <body.npz>
    d = np.load(sys.argv[1]); c = Carrier.build(d["v"], d["f"])
    c.save(); print("carrier", c.V.shape, "max bones per point", int((c.W > .004).sum(1).max()), {n: round(float(c.W[:, i].max()), 2) for n, i in IX.items()})
