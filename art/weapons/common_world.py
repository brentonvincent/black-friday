"""Black Friday - the complete gun in one piece, <gun>_world.bfm: parts at rest, for enemies, teammates, dropped guns and displays.
Stage "world" of common.py; runs in Blender on the finished work file and changes nothing in it. Same texture set and layout as the loose parts.
Each level drops the pieces that are too small to see at its distance, unless they close a hole right through the gun, and simplifies every other piece only as far as
the allowed error, so nothing falls apart."""
import bpy, os, sys, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import bfexport as bx

LEVELS = ((3.5, .22, 4.0, 27), (10.0, .70, 12.0, 33), (1e9, 1.8, 22.0, 42))      # used up to this distance (m), allowed error (mm), smallest piece that is still drawn (mm), angle up to which a corner stays round (degrees)
STEPS = (.03, .05, .08, .12, .18, .26, .37, .52, .72, 1.0)


def solids(spec):
    """The gun's closed pieces in mm: list of dict(V, T, U corner uvs, N corner normals, mat)."""
    P = spec["parts"]; hide = spec["extra"].get("hidden", []); out = []
    for k, v in P.items():
        ob = bpy.data.objects.get(v["name"])
        if ob is None or k in hide: continue
        me = ob.data; nt = len(me.polygons); g = lambda src, a, n, t=np.float32: (lambda x: (src.foreach_get(a, x), x)[1])(np.empty(n, t))
        co = g(me.vertices, "co", len(me.vertices) * 3).reshape(-1, 3).astype(float) * 1000 + np.array(ob.location) * 1000; T = g(me.loops, "vertex_index", nt * 3, np.int32).reshape(-1, 3); U = g(me.uv_layers[0].data, "uv", nt * 6).reshape(-1, 3, 2).astype(float); N = g(me.loops, "normal", nt * 9).reshape(-1, 3, 3).astype(float)
        sid = np.round(g(me.attributes["ids"].data, "vector", nt * 3).reshape(-1, 3)[:, 0]).astype(int); mi = g(me.polygons, "material_index", nt, np.int32); names = [m.name.split(".0")[0] for m in me.materials]
        for s in np.unique(sid):
            f = sid == s; u, inv = np.unique(T[f], return_inverse=True); m = names[mi[f][0]]; out.append(dict(V=co[u], T=inv.reshape(-1, 3), U=U[f], N=N[f], paint=spec["solids"][int(s) - 1]["mat"], mat=spec["material"] if m == spec["material"] + "_irons" else m))
    return out


def simplify(s, err, ob):
    """Fewest triangles of a piece that stay within err mm of the original, both ways."""
    V, T, U = s["V"], s["T"], s["U"]; n = len(T); me = bpy.data.meshes.new("t"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).reshape(-1)); me.loops.add(n * 3); me.loops.foreach_set("vertex_index", T.astype(np.int32).reshape(-1))
    me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True); me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(np.float32).reshape(-1)); old = ob.data; ob.data = me
    if old: bpy.data.meshes.remove(old)
    tree = s["tree"]; rng = np.random.default_rng(1); C = V[T].mean(1); smp = np.concatenate([V, C]); smp = smp[rng.permutation(len(smp))[:500]]

    def attempt(r):
        ob.modifiers[0].ratio = r; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = ob.evaluated_get(dg).to_mesh(); k = len(e.polygons)
        if k == 0 or len(e.loops) != k * 3: ob.evaluated_get(dg).to_mesh_clear(); return None
        v = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(float); t = np.empty(k * 3, np.int32); e.loops.foreach_get("vertex_index", t); t = t.reshape(-1, 3); u = np.empty(k * 6, np.float32); e.uv_layers[0].data.foreach_get("uv", u); u = u.reshape(-1, 3, 2).astype(float); ob.evaluated_get(dg).to_mesh_clear()
        a = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1); f = a > 1e-6; t, u = t[f], u[f]
        if len(t) < 2: return None
        near = BVHTree.FromPolygons(v.tolist(), t.tolist()); d = np.array([near.find_nearest(Vector(q))[3] for q in smp]); back = np.concatenate([v[np.unique(t)], v[t].mean(1)]); back = back[rng.permutation(len(back))[:300]]; b = np.array([tree.find_nearest(Vector(q))[3] for q in back])
        return max(np.percentile(d, 97), .6 * d.max(), np.percentile(b, 97)), v, t, u
    lo, hi, best = 0, len(STEPS) - 1, None
    while lo < hi:
        m = (lo + hi) // 2; r = attempt(STEPS[m]) if STEPS[m] * n >= 3.5 else None
        if r and r[0] <= err: hi = m; best = r
        else: lo = m + 1
    return best[1:] if best else (V, T, U)


def surface_normal(s, q):
    """Shading normals of the original piece at the points next to q."""
    hit = [s["tree"].find_nearest(Vector(x)) for x in q]; idx = np.array([h[2] for h in hit]); P = np.array([tuple(h[0]) for h in hit]); a, b, d = (s["V"][s["T"][idx, k]] for k in range(3)); e0, e1, e2 = b - a, d - a, P - a
    d00, d01, d11, d20, d21 = (np.einsum("ij,ij->i", x, y) for x, y in ((e0, e0), (e0, e1), (e1, e1), (e2, e0), (e2, e1))); den = np.where(np.abs(d00 * d11 - d01 * d01) < 1e-12, 1, d00 * d11 - d01 * d01); w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den
    n = s["N"][idx, 0] * (1 - w1 - w2)[:, None] + s["N"][idx, 1] * w1[:, None] + s["N"][idx, 2] * w2[:, None]; return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def build(name, pieces, main, bend):
    """One Blender mesh in metres; the normals come from the original surface, so the baked normal map still fits.
    Where an edge radius was simplified away, the normal is taken further inside the face: flat faces stay flat and the edge becomes a clean one."""
    vo = 0; A = [[], [], [], [], []]; mats = [main]; limit = np.cos(np.radians(bend))
    for s, (v, t, u) in pieces:
        p = v[t]; c = p.mean(1, keepdims=True); fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]; fn = np.repeat(fn, 3, 0); n = fn.copy(); todo = np.ones(len(fn), bool)
        for step in (.10, .25, .45, .70, 1.0):
            k = np.nonzero(todo)[0]
            if not len(k): break
            m = surface_normal(s, (p + (c - p) * step).reshape(-1, 3)[k]); ok = np.einsum("ij,ij->i", m, fn[k]) > limit; n[k[ok]] = m[ok]; todo[k[ok]] = False
        flat = t.reshape(-1); order = np.argsort(flat, kind="stable"); cut = np.nonzero(np.diff(flat[order]))[0] + 1
        for grp in np.split(order, cut):                                 # corners of one point that nearly agree share one normal (and one vertex in the file)
            left = grp
            while len(left): same = n[left] @ n[left[0]] > .982; w = n[left[same]].sum(0); n[left[same]] = w / np.linalg.norm(w); left = left[~same]
        if s["mat"] not in mats: mats.append(s["mat"])
        A[0].append(v * .001); A[1].append(t + vo); A[2].append(u); A[3].append(n.reshape(-1, 3, 3)); A[4].append(np.full(len(t), mats.index(s["mat"]))); vo += len(v)
    V, T, U, N, M = (np.concatenate(x) for x in A); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).reshape(-1)); me.loops.add(len(T) * 3); me.loops.foreach_set("vertex_index", T.astype(np.int32).reshape(-1)); me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32)); me.polygons.foreach_set("material_index", M.astype(np.int32)); me.update(calc_edges=True)
    for m in mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(np.float32).reshape(-1)); me.shade_smooth(); me.normals_split_custom_set(N.reshape(-1, 3).astype(np.float32)); me.update(); return me


def closes_hole(s, rest):
    """True when you could look right through the gun where this piece sits: the line of sight is free in the middle and blocked all around."""
    c = (s["V"].max(0) + s["V"].min(0)) / 2; free = lambda o, d: rest.ray_cast(Vector(o - d * 600), Vector(d), 1200)[0] is None
    for d in ((1, 0, 0), (1, .3, 0), (1, -.3, 0), (1, 0, .3), (1, 0, -.3), (0, 0, 1)):
        d = np.array(d, float) / np.linalg.norm(d); a = np.cross(d, (0, 1, 0)); a /= np.linalg.norm(a); b = np.cross(d, a)
        if free(c, d) and sum(not free(c + (a * np.cos(w) + b * np.sin(w)) * s["size"] * .62, d) for w in np.arange(8) * np.pi / 4) >= 6: return True
    return False


def level(S, err, small, tmp):
    """The pieces of one detail level with their simplified shapes."""
    big = [s for s in S if s["size"] >= small]; V, T, b = [], [], 0
    for s in big: V.append(s["V"]); T.append(s["T"] + b); b += len(s["V"])
    rest = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist()); out = []
    for s in big + [s for s in S if s["size"] < small and closes_hole(s, rest)]:
        tape = s["paint"] in ("hivis", "reflex"); v, t, u = simplify(s, err * (.4 if tape else 1), tmp)
        if tape:                                                     # thin layers are lifted by the allowed error, or what lies below them pokes through
            n = np.zeros_like(v); f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); [np.add.at(n, t[:, k], f) for k in range(3)]; v = v + n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None] * err * .8
        out.append((s, (v, t, u)))
    return out


def export_world(spec):
    t0 = time.time(); S = solids(spec); name = spec["name"] + "_world"
    if len({v["name"] for k, v in spec["parts"].items() if k not in spec["extra"].get("hidden", [])}) < 2: return print(f"[weapons] {spec['name']} is one piece already")
    S = [s for s in S if s["mat"] == spec["material"] or np.ptp(s["V"], 0).max() > 9]                                  # tiny glowing dots would cost a draw call of their own
    for s in S: s["tree"] = BVHTree.FromPolygons(s["V"].tolist(), s["T"].tolist()); s["size"] = np.linalg.norm(s["V"].max(0) - s["V"].min(0))
    for ob in list(bpy.data.objects): ob.hide_viewport = True
    tmp = bpy.data.objects.new("tmp", bpy.data.meshes.new("t0")); bpy.context.scene.collection.objects.link(tmp); d = tmp.modifiers.new("d", 'DECIMATE'); d.use_collapse_triangulate = True; made = {}
    top, low = np.max([s["V"].max(0) for s in S], 0), np.min([s["V"].min(0) for s in S], 0); fine = min(1, max(.4, (top - low).max() / 550))      # small guns are held to a smaller error
    for i, (dist, err, small, bend) in enumerate(LEVELS): made[1 / (i + 1)] = build(f"{name}{i}", level(S, err * fine, small * fine, tmp), spec["material"], bend)
    socks = []
    for n, at, f, u, on in spec["sockets"]:
        if on != "body" or n in spec["parts"]: continue
        f, u = Vector(f).normalized(), Vector(u).normalized(); u = (u - f * u.dot(f)).normalized(); socks.append(bx.socket(n, tuple(np.array(at) * .001), rot=Matrix((f.cross(u), f, u)).transposed().to_euler()))
    bpy.context.view_layer.update(); ob = bpy.data.objects.new(name, made[1.0]); bpy.context.scene.collection.objects.link(ob); keep = bx._eval_mesh; bx._eval_mesh = lambda o, ratio, arm: made[ratio].copy()      # each level is its own finished mesh
    try: bx.export_mesh(ob, name, lods=tuple((1 / (i + 1), l[0]) for i, l in enumerate(LEVELS)), sockets=socks)
    finally: bx._eval_mesh = keep
    print(f"[weapons] {name}: {len(S)} pieces, {time.time() - t0:.1f} s")
