"""Black Friday - puts the base person together in Blender.
blender -b --factory-startup -P art/characters/base_build.py -- low       game mesh of every part -> base_src/frames.npz (exact normals and tangents for the bake)
                                                             -- ao        ambient occlusion of the fine cloth, at every fine point -> base_src/ao.npz
                                                             -- export    data/mesh/chr_base_tac.bfm with 3 LODs
Other scripts import low_mesh(), fine_mesh() and person() from here. Only the right glove, boot, sole and eye exist as data; the left ones are mirrored copies.
"""
import heapq, os, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "base_src"); ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
PARTS = {"trousers": "chr_trousers", "shirt": "chr_shirt", "glove": "chr_gloves", "boot": "chr_boots", "sole": "chr_boots", "face": "chr_skin", "eye": "chr_skin", "hood": "chr_balaclava"}
PAIR = ("glove", "boot", "sole", "eye"); _c = {}


def data(n):
    if n not in _c:
        d = dict(np.load(f"{SRC}/{n}.npz")); f = f"{SRC}/puff.npz"; p = np.load(f) if os.path.exists(f) else {}; u = np.load(f"{SRC}/uv.npz"); d["uv"] = u[f"{n}_uv"].astype(float); X, G = d["X"].astype(float), d["G"]
        if f"{n}_S" in p: X0 = X; X = calm(X, G, p[f"{n}_S"]); d["X"] = X; d["P"] = d["P"] + (X - X0)[:len(d["P"])]
        N = fine_normals(X, G); d["NX"] = N; Q = d["Q"]; S = G.shape[1] - 1; P = d["P"].astype(float)
        c = np.stack([G[:, 0, 0], G[:, 0, S], G[:, S, S], G[:, S, 0]], 1); NP = np.zeros_like(P); np.add.at(NP, Q.reshape(-1), N[c.reshape(-1)]); NP /= np.linalg.norm(NP, axis=1, keepdims=True) + 1e-12
        d["XP"] = X + N * p[f"{n}_X"][:, None] if f"{n}_X" in p else X; d["PP"] = P + NP * p[f"{n}_P"][:, None] if f"{n}_P" in p else P; _c[n] = d
    return _c[n]


def fine_faces(G): return np.stack([G[:, :-1, :-1], G[:, :-1, 1:], G[:, 1:, 1:], G[:, 1:, :-1]], -1).reshape(-1, 4)


def calm(X, G, w, it=90):
    """Takes the folds out where a pocket or patch lies on top (w = 1)."""
    q = fine_faces(G); e = np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]); e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.sort(e, 1), axis=0); n = len(X); c = np.bincount(e.reshape(-1), minlength=n).clip(1)[:, None]; Y = X.copy(); w = np.asarray(w, float)[:, None]
    for _ in range(it): s = np.stack([np.bincount(e[:, 0], Y[e[:, 1], k], n) + np.bincount(e[:, 1], Y[e[:, 0], k], n) for k in range(3)], 1) / c; Y = Y + .65 * w * (s - Y)
    return Y


def fine_normals(X, G):
    q = fine_faces(G); p = X[q]; n = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]); N = np.zeros_like(X)
    for k in range(4): np.add.at(N, q[:, k], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


TARGET = {"trousers": 2960, "shirt": 4060, "glove": 1170, "boot": 640, "sole": 188, "face": 340, "eye": 98, "hood": 2400}            # triangles of each part in the game mesh (13.9 k for the whole person)


def low_mesh(n):
    """Game mesh of a part: V (positions), F (triangles), UV (triangles, 3, 2). It starts from the quads of the pattern; the quad sides where the fine cloth, also bent by the usual poses, leaves the straight line most are split at that place until the budget is used, and all points are then moved so that the mesh fits the fine surface best."""
    d = data(n)
    if "low" in d: return d["low"]
    Q, G, X, uvq = d["Q"], d["G"], d["XP"], d["uv"]; S = G.shape[1] - 1; h = S // 2; nq = len(Q); nc = len(d["P"]); C4 = [(0, 0), (0, S), (S, S), (S, 0)]; M4 = [(0, h), (h, S), (S, h), (h, 0)]; side = np.stack([G[:, a, b] for a, b in M4], 1)
    tri = np.array([len(set(q)) < 4 for q in Q.tolist()]); base = int((~tri).sum() * 2 + tri.sum())
    line = [[G[:, 0, k] for k in range(S + 1)], [G[:, k, S] for k in range(S + 1)], [G[:, S, k] for k in range(S + 1)], [G[:, k, 0] for k in range(S + 1)]]
    tips = np.isin(d["qtag"], ["tip"]) if n == "glove" else np.zeros(nq, bool); f = f"{SRC}/poses.npz"; pose = np.load(f) if n in ("shirt", "trousers", "glove", "boot") and os.path.exists(f) else None
    ids, inv = np.unique(np.stack([np.stack(l, 1) for l in line]), return_inverse=True); inv = inv.reshape(4, nq, S + 1); PX, PW = [X[ids]], [1.]                                          # the points of all sides, at rest and in the poses
    if pose is not None: import base_weights as BW; W4 = BW.four(BW.Carrier.load(legs=False).at(X[ids])); H4 = np.c_[X[ids], np.ones(len(ids))]; PX += [np.einsum("nb,bij,nj->ni", W4, K_, H4)[:, :3] for K_ in pose["K"]]; PW = [.25] + (.75 * pose["w"] / pose["w"].sum()).tolist()
    PX, PW = np.stack(PX), np.array(PW)[:, None]; own, where, free = {}, {}, {}
    for i in range(nq):
        for e in range(4):
            m = int(side[i, e]); own.setdefault(m, []).append(i); free[m] = Q[i, e] != Q[i, (e + 1) % 4]
            if m not in where: where[m] = (e, i)
    care = np.ones(len(X))                                                                           # places people look at get more triangles than their size asks for: fingertips, the outline of the crown, the opening of the hood
    if tips.any(): care[np.unique(G[tips])] = 3.5
    if n == "hood":
        rim = X[np.unique(G[np.asarray(d["qtag"]) == "lip"][:, 0])]; t = np.concatenate([np.sqrt(((x[:, None] - rim) ** 2).sum(2).min(1)) for x in np.array_split(X, 60)]); care = 1 + 1.6 * np.clip((X[:, 2] - 1.715) / .025, 0, 1) + 1.0 * np.clip((.016 - t) / .006, 0, 1)
    def worst(m, a, b):
        """Where the side m leaves the straight line between its points a and b most: (how far, which point)."""
        g = 1 if S < 10 else 2; k = np.arange(a + g, b - g + 1)
        if not len(k): return 0., -1
        e, i = where[m]; l = PX[:, inv[e, i]]; u = ((k - a) / (b - a))[None, :, None]; r = (np.linalg.norm(l[:, k] - (l[:, a:a + 1] * (1 - u) + l[:, b:b + 1] * u), axis=2) * PW).sum(0); j = int(r.argmax()); return float(r[j]) * care[line[e][k[j]][i]], int(k[j])
    count = lambda K: K - 2 if K < 8 else K; corners = np.where(tri, 3, 4); total = base; cut = {}; crown = lambda m: n == "hood" and X[m, 2] > 1.742 and np.linalg.norm(X[line[where[m][0]][S][where[m][1]]] - X[line[where[m][0]][0][where[m][1]]]) > .014; heap = [(-r * (1e4 if crown(m) else 1), m, 0, S, k) for m in own if free[m] for r, k in (worst(m, 0, S),) if k > 0]; heapq.heapify(heap)          # all long sides on the crown are split, or its outline would show corners
    while heap and total < TARGET[n]:
        r, m, a, b, k = heapq.heappop(heap); total += sum(count(corners[i] + 1) - count(corners[i]) for i in own[m]); corners[own[m]] += 1; e, i = where[m]; cut.setdefault(m, []).append(int(line[e][k][i]))
        if len(cut[m]) < 3: [heapq.heappush(heap, (-q, m, a_, b_, j)) for a_, b_ in ((a, k), (k, b)) for q, j in (worst(m, a_, b_),) if j > 0]
    used = {}; pts = []; F, UV, tq, tp = [], [], [], []
    def vid(f):
        if f < nc: return f
        if f not in used: used[f] = nc + len(pts); pts.append(f)
        return used[f]
    def dist(i, T):
        c = np.mean(T, 0); x = X[[G[i][a] for a in T]].mean(0); a, b = min(max(int(round(c[0])), 0), S), min(max(int(round(c[1])), 0), S); return np.linalg.norm(x - X[G[i, a, b]])
    for i in range(nq):
        poly, own_id = [], {}; flat = [G[i][C4[e]] == G[i][C4[(e + 1) % 4]] for e in range(4)]                    # flat: two corners in one point (a stored triangle), it counts once, in the middle
        for e in range(4):
            if not flat[e - 1]: poly.append(M4[e] if flat[e] else C4[e]); own_id[poly[-1]] = int(G[i][C4[e]])
            on = [int(l[i]) for l in line[e]]; ks = sorted((on.index(c) for c in cut.get(int(side[i, e]), [])), reverse=e > 1); poly += [((0, k), (k, S), (S, k), (k, 0))[e] for k in ks]
        K = len(poly); area = lambda T: (T[1][0] - T[0][0]) * (T[2][1] - T[0][1]) - (T[2][0] - T[0][0]) * (T[1][1] - T[0][1])
        if K >= 8: T3 = [((h, h), poly[k], poly[(k + 1) % K]) for k in range(K)]
        elif K == 3: T3 = [tuple(poly)]
        else:                                                                                     # cheapest way to cut the polygon into triangles
            memo = {}
            def best(a, b):
                if b - a < 2: return 0., ()
                if (a, b) not in memo:
                    r = (1e9, ())
                    for c in range(a + 1, b):
                        T = (poly[a], poly[c], poly[b]); w = 1e6 if abs(area(T)) < 1e-9 else dist(i, T) * abs(area(T)); x, y = best(a, c), best(c, b); r = min(r, (w + x[0] + y[0], x[1] + y[1] + (T,)), key=lambda q: q[0])
                    memo[a, b] = r
                return memo[a, b]
            T3 = best(0, K - 1)[1]
        for T in T3: F.append([vid(own_id.get(p, int(G[i][p]))) for p in T]); tq.append(i); tp.append(T)
    F, tq, tp = np.array(F), np.array(tq), np.array(tp, float) / S; v, u = tp[..., 0], tp[..., 1]; q = uvq[tq]; UV = ((1 - u) * (1 - v))[..., None] * q[:, None, 0] + (u * (1 - v))[..., None] * q[:, None, 1] + (u * v)[..., None] * q[:, None, 2] + ((1 - u) * v)[..., None] * q[:, None, 3]
    V0 = np.concatenate([X[:nc], X[pts]]) if pts else X[:nc].copy()
    # least squares: every fine point belongs to one triangle and is a mix of its three corners
    g = np.stack(np.meshgrid(np.arange(S + 1), np.arange(S + 1), indexing="ij"), -1).reshape(-1, 2) / S; ii, ww, ff = [], [], []; order = np.argsort(tq, kind="stable"); st = np.searchsorted(tq[order], np.arange(nq + 1))
    for i in range(nq):
        free = np.ones(len(g), bool)
        for t in order[st[i]:st[i + 1]]:
            a, b, c = tp[t]; D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(D) < 1e-12: continue
            w1 = ((g[:, 0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (g[:, 1] - a[1])) / D; w2 = ((b[0] - a[0]) * (g[:, 1] - a[1]) - (g[:, 0] - a[0]) * (b[1] - a[1])) / D; ok = free & (w1 > -1e-6) & (w2 > -1e-6) & (w1 + w2 < 1 + 1e-6); free &= ~ok; k = np.flatnonzero(ok); ii.append(np.repeat(F[t][None], len(k), 0)); ww.append(np.stack([1 - w1[k] - w2[k], w1[k], w2[k]], 1)); ff.append(G[i].reshape(-1)[k])
    ii, ww, ff = np.concatenate(ii), np.concatenate(ww), np.concatenate(ff); nv = len(V0); den = np.bincount(ii.reshape(-1), ww.reshape(-1), nv) + 1e-9; V = V0.copy(); lam = .06
    for _ in range(60):
        r = X[ff] - (V[ii] * ww[..., None]).sum(1); acc = np.stack([np.bincount(ii.reshape(-1), (r[:, None, k] * ww).reshape(-1), nv) for k in range(3)], 1); V += (acc / den[:, None]) * 1.2 + lam * (V0 - V)
    if tips.any(): k = np.unique(F[tips[tq]]); V[k] = V0[k] + .6 * (V[k] - V0[k])                    # here the best fit would push corners out of the round shape
    r = np.linalg.norm(X[ff] - (V[ii] * ww[..., None]).sum(1), axis=1); d["fit"] = (r.mean(), np.percentile(r, 99)); d["pts"] = pts; d["low"] = (V, F, UV); return d["low"]


# ================================================================ Blender side
def make(name, V, F, uv=None, mat=None, mirror=False):
    import bpy
    V = np.asarray(V, float) * (-1, 1, 1) if mirror else np.asarray(V, float); F = F[:, ::-1] if mirror else F; me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist())
    if uv is not None: l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", (uv[:, ::-1] if mirror else uv).reshape(-1).astype(np.float32))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat: me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    return ob


def person(which=None):
    """Game meshes of all parts (left copies mirrored); returns {name: object}."""
    out = {}
    for n, m in PARTS.items():
        if which and n not in which: continue
        V, F, uv = low_mesh(n)
        for s in ((0, 1) if n in PAIR else (0,)): out[n + ("_l" if s else "_r" if n in PAIR else "")] = make(n + ("_l" if s else ""), V, F, uv, m, bool(s))
    return out


def fine(which=None, relief=True):
    out = {}
    for n in PARTS:
        if which and n not in which: continue
        d = data(n); F = fine_faces(d["G"])
        ok = np.array([len(set(f)) for f in F.tolist()]) == 4 if n in ("face", "eye", "hood") else None
        faces = F.tolist() if ok is None else [list(dict.fromkeys(f)) for f in F.tolist() if len(set(f)) >= 3]
        for s in ((0, 1) if n in PAIR else (0,)):
            import bpy
            X = (d["XP"] if relief else d["X"]) * ((-1, 1, 1) if s else (1, 1, 1)); me = bpy.data.meshes.new(n); me.from_pydata(np.asarray(X, float).tolist(), [], [f[::-1] for f in faces] if s else faces); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update(); ob = bpy.data.objects.new(n + ("_l" if s else ""), me); bpy.context.scene.collection.objects.link(ob); out[ob.name] = ob
    return out


def dump_frames():
    import bpy
    out = {}
    for n in PARTS:
        V, F, uv = low_mesh(n); ob = make(n, V, F, uv); me = ob.data; me.calc_tangents(uvmap="UVMap"); g = lambda a, k: (lambda b: (me.loops.foreach_get(a, b), b)[1])(np.empty(len(me.loops) * k, np.float32)).reshape(-1, 3, k); out.update({f"{n}_V": V.astype(np.float32), f"{n}_F": F, f"{n}_uv": uv.astype(np.float32), f"{n}_N": g("normal", 3), f"{n}_T": g("tangent", 3), f"{n}_S": g("bitangent_sign", 1)[..., 0]}); f = data(n)["fit"]; print(f"  {n}: {len(F)} triangles{' x 2' if n in PAIR else ''}, distance to the fine surface {f[0] * 1000:.2f} mm (99 %: {f[1] * 1000:.1f} mm)")
    np.savez_compressed(f"{SRC}/frames.npz", **out); print("triangles of the whole person:", sum(len(out[f"{n}_F"]) * (2 if n in PAIR else 1) for n in PARTS))


def bake_ao(dist=.22, samples=96):
    import bpy
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples; sc.render.threads_mode = "FIXED"; sc.render.threads = 6; sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.light_settings.distance = dist; obs = fine(); m = bpy.data.materials.new("m"); out = {}
    for o in obs.values(): o.data.materials.append(m); a = o.data.color_attributes.new("ao", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = a
    sc.render.bake.target = "VERTEX_COLORS"
    for k, o in obs.items():
        if k.endswith("_l"): continue
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="AO"); a = np.empty(len(o.data.vertices) * 4, np.float32); o.data.color_attributes["ao"].data.foreach_get("color", a); a = a.reshape(-1, 4)[:, 0]; out[k] = a; print(f"  ao {k}: mean {a.mean():.2f}, darkest {a.min():.2f}", flush=True)
    np.savez_compressed(f"{SRC}/ao.npz", **out)


def dirt(n, V):
    """Vertex dirt (shader: darker, browner, rougher)."""
    z = V[:, 2]; k = np.zeros(len(V))
    if n in ("boot", "sole"): k = .10 + .30 * np.clip((.10 - z) / .10, 0, 1)
    if n == "trousers": k = .22 * np.clip((.46 - z) / .22, 0, 1) + .10 * np.exp(-((z - .50) / .07) ** 2) * (V[:, 1] > 0)
    if n == "glove": k = np.full(len(V), .06)
    return k


def build():
    """The whole person bound to the skeleton: (armature, {part: object})."""
    import bpy, base_rig as R, base_weights as BW
    arm = R.build_armature(); car = BW.Carrier.load(); obs = person()
    for k, o in obs.items():
        n = k[:-2] if k[-2:] in ("_l", "_r") else k; V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); c = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); C = np.zeros((len(V), 4), np.float32); C[:, 0] = 1; C[:, 1] = dirt(n, V); C[:, 3] = 1; c.data.foreach_set("color", C.reshape(-1))
        if n in ("face", "eye"): BW.apply_rigid(o, arm, "head")
        else: BW.apply(o, arm, car)
    return arm, obs


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    import bpy, bfexport as bx
    bx.reset()
    if "low" in a: dump_frames()
    if "ao" in a: bake_ao()
    if "export" in a:
        arm, obs = build(); bx.export_mesh(list(obs.values()), "chr_base_tac", lods=[(1.0, 10), (.355, 25), (.098, 1e9)], armature=arm, skeleton="human")


if __name__ == "__main__": main()
