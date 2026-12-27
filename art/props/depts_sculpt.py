"""Mannequins and the giant plush bear: generated sculpts made into game meshes.
  blender -b --factory-startup -P art/props/depts_sculpt.py -- bake [names]      reduce, unwrap, bake normals and occlusion   (needs art/props/depts_src/sculpt_*.npz)
  blender -b --factory-startup -P art/props/depts_sculpt.py -- lods [names]      middle and far version from the near one (after every bake)
  <gen3d python> art/props/depts_sculpt.py paint [names]                          colors from the photo, back and sides by region -> art/out/tex/dp_*.png
  blender -b --factory-startup -P art/props/depts_sculpt.py -- [mesh names]       write data/mesh"""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); SRC = os.path.join(HERE, "depts_src"); TEX = os.path.join(ROOT, "art", "out", "tex"); WORK = os.path.join(ROOT, "build", "scratch", "props_depts", "sculpt")
# name -> (sculpt, photo, height in meters, extra squeeze (x, depth), triangles, texture)
S = dict(manq_a=("mannequin_m_2", "mannequin_m_input.png", 1.835, (.97, 1.0), (6400, 2000, 460), 1024), manq_b=("mannequin_f3_1", "mannequin_f3_input.png", 1.800, (1.0, 1.0), (5600, 1800, 420), 1024), bear=("bear_2", "bear_input.png", 1.58, (.90, 1.0), (6000, 1900, 420), 1024))
EYES = ((445, 258), (571, 262))                              # pixels in the bear's photo
def to_game(v, h, sq, knee=0.0):
    """Sculpt axes (x right, y up, z to the viewer) -> ours: front +Y, up +Z, feet at 0."""
    k = h / (v[:, 1].max() - v[:, 1].min()); o = np.stack([-v[:, 0] * k * sq[0], v[:, 2] * k * sq[1], (v[:, 1] - v[:, 1].min()) * k], 1); t = np.clip(o[:, 2] / (.52 * h), 0, 1); o[:, 1] -= knee * np.sin(np.pi * t) ** 2; return o

# ------------------------------------------------------------------------------------------------ Blender: reduce and bake
def bake(names):
    import bpy
    for n in names:
        sc, photo, h, sq, tris, px = S[n]; bpy.ops.wm.read_factory_settings(use_empty=True); keep = os.path.join(SRC, f"sculpt_{n}.npz"); raw = os.path.join(WORK, sc + ".npz")
        def obj(name, V, T):
            me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); me.loops.add(len(T) * 3); me.loops.foreach_set("vertex_index", np.asarray(T, np.int32).ravel()); me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(len(T)) * 3); me.update(calc_edges=True); me.validate(); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
        def arrays(o):
            dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); Lp = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", Lp); N = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", N); uv = None
            if me.uv_layers: uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)[Lp].reshape(-1, 3, 2)
            r = V.reshape(-1, 3).copy(), T.reshape(-1, 3).copy(), N.reshape(-1, 3)[Lp].reshape(-1, 3, 3).copy(), uv; o.evaluated_get(dg).to_mesh_clear(); return r
        def reduce(o, want, name, have=None):
            m = o.modifiers.new("d", 'DECIMATE'); m.ratio = min(1, want / (have or len(o.data.polygons))); V, T, N, uv = arrays(o); o.modifiers.remove(m); q = obj(name, V, T)
            if uv is not None: l = q.data.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", uv.ravel())
            return q
        if os.path.exists(raw): d = np.load(raw); hi = obj("hi", to_game(d["v"].astype(np.float32), h, sq, .085 if n == "manq_a" else 0), d["t"]); mid = reduce(hi, 90000, "mid"); V, T, _, _ = arrays(mid); np.savez_compressed(keep, v=V.astype(np.float32), t=T.astype(np.uint32)); print(n, "kept", len(T), "triangles", flush=True)
        else: d = np.load(keep); hi = mid = obj("hi", d["v"], d["t"])
        lo = reduce(mid, tris[0], "lod0"); bpy.ops.object.select_all(action='DESELECT'); lo.select_set(True); bpy.context.view_layer.objects.active = lo
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.0004); bpy.ops.mesh.delete_loose(); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=.006, area_weight=.2, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
        L = [lo, reduce(lo, tris[1], "lod1", len(lo.data.polygons)), reduce(lo, tris[2], "lod2", len(lo.data.polygons))]; out = {}
        for i, o in enumerate(L): V, T, N, uv = arrays(o); assert uv is not None and uv.max() > .5, "no UVs"; out.update({f"v{i}": V, f"t{i}": T, f"n{i}": N, f"u{i}": uv}); print(n, "lod", i, len(T), flush=True)
        np.savez_compressed(os.path.join(SRC, f"game_{n}.npz"), **out)
        s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = 6; w = bpy.data.worlds.new("w"); s.world = w; w.light_settings.distance = .16; mt = bpy.data.materials.new("b"); mt.use_nodes = True; lo.data.materials.append(mt); hi.data.materials.append(bpy.data.materials.new("h")); nd = mt.node_tree.nodes.new("ShaderNodeTexImage"); mt.node_tree.nodes.active = nd
        for o in list(s.objects): o.hide_render = o not in (lo, hi); o.select_set(o in (lo, hi))
        bpy.context.view_layer.objects.active = lo; b = s.render.bake; b.use_selected_to_active = True; b.cage_extrusion = .018; b.max_ray_distance = .04; b.margin = 10; b.normal_space = 'TANGENT'
        for kind, smp in (("NORMAL", 8), ("AO", 48)):
            im = bpy.data.images.new(kind, px, px, float_buffer=False, is_data=True); nd.image = im; s.cycles.samples = smp; bpy.ops.object.bake(type=kind); im.filepath_raw = os.path.join(WORK, f"{n}_{kind.lower()}.png"); im.file_format = 'PNG'; im.save(); print(n, kind, "baked", flush=True)

def seen_outside(V, T, low=-14):
    """Which triangles can somebody see who walks around the thing (never from further below than `low` degrees)? The lining inside a coat is not: in a coarse version it would poke through the cloth."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    P = [Vector(v) for v in np.asarray(V, float).tolist()]; bv = BVHTree.FromPolygons(P, [tuple(t) for t in np.asarray(T).tolist()], all_triangles=True); F = [(P[b] - P[a]).cross(P[c] - P[a]).normalized() for a, b, c in np.asarray(T).tolist()]; keep = []
    D = [Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) for e in map(math.radians, (low, 0, 14, 32, 55, 80)) for a in np.arange(0, 2 * math.pi, math.pi / 14)]; B = ((.34, .33, .33), (.80, .10, .10), (.10, .80, .10), (.10, .10, .80), (.45, .45, .10), (.10, .45, .45), (.45, .10, .45))
    def free(p, d, f):                                       # nothing that faces the viewer lies between this point and him
        o = p + f * 2e-4
        for _ in range(12):
            h = bv.ray_cast(o, d)
            if h[2] is None: return True
            if F[h[2]].dot(d) > 1e-4: return False
            o = h[0] + d * 1e-4
        return False
    for i, t in enumerate(np.asarray(T).tolist()): pts = [P[t[0]] * a + P[t[1]] * b + P[t[2]] * c for a, b, c in B]; keep.append(any(F[i].dot(d) > .04 and free(p, d, F[i]) for d in D for p in pts))
    return np.array(keep)
def lods(names, want={"manq_a": (2300, 1120), "manq_b": (2700, 1500), "bear": (2000, 960)}):
    """Middle and far version from the near one. Every triangle takes its texture place from the near triangle under its middle, so it never stretches across two islands of the texture."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from depts_soft import decimated, _bary
    for n in names:
        p = os.path.join(SRC, f"game_{n}.npz"); g = dict(np.load(p)); V, T, N, U = g["v0"], g["t0"], g["n0"], g["u0"]; HV = [Vector(v) for v in V.tolist()]; HT = [tuple(t) for t in T.tolist()]; bv = BVHTree.FromPolygons(HV, HT, all_triangles=True)
        par = list(range(len(T))); first = {}                # islands of the texture: triangles that share a point AND its place in the texture
        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for i, t in enumerate(HT):
            for k in range(3): q = (t[k], round(float(U[i, k, 0]), 5), round(float(U[i, k, 1]), 5)); j = first.setdefault(q, i); par[find(i)] = find(j)
        isl = [find(i) for i in range(len(T))]; me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], T.tolist()); me.update(); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o)
        def spot(tri, pt):                                   # texture place of a point beside or on a near triangle
            a, b, c = (HV[j] for j in HT[tri]); e1, e2, d = b - a, c - a, pt - a; d11, d12, d22, r1, r2 = e1.dot(e1), e1.dot(e2), e2.dot(e2), d.dot(e1), d.dot(e2); q = d11 * d22 - d12 * d12
            if abs(q) < 1e-14: return U[tri].mean(0)
            s, t = (d22 * r1 - d12 * r2) / q, (d11 * r2 - d12 * r1) / q; return U[tri, 0] + s * (U[tri, 1] - U[tri, 0]) + t * (U[tri, 2] - U[tri, 0])
        isl_n = {}
        for i in isl: isl_n[i] = isl_n.get(i, 0) + 1
        def under(pt, fn, size):                             # near triangle that shows through at this place: straight in from the outside, never the lining behind it or a crumb of the texture
            got = []
            for back in (.0, .012, .03, .05):
                h = bv.ray_cast(pt + fn * (back + .0005), -fn, .10)
                if h[1] is not None and h[1].dot(fn) > .25: got.append((abs((h[0] - pt).length) + (.02 if size[isl[h[2]]] < 12 else 0), h[2]))
            for back in (0, .01, .025):
                h = bv.find_nearest(pt + fn * back)
                if h[1] is not None and h[1].dot(fn) > .35: got.append(((h[0] - pt).length * 1.1 + (.02 if size[isl[h[2]]] < 12 else 0), h[2]))
            return min(got)[1] if got else bv.find_nearest(pt)[2]
        res = 512; own, cov = raster(U, T, np.repeat(np.array(isl, np.float32)[:, None, None], 3, 1), res); own = np.where(cov, np.round(own[..., 0]), -1).astype(np.int32)
        while (own < 0).any():                               # texture islands grown over the empty space, like the colors
            for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)): q = np.roll(own, sh, ax); own = np.where(own < 0, q, own)
        bary = np.array([(a / 6, b / 6, 1 - a / 6 - b / 6) for a in range(7) for b in range(7 - a)])
        def fit_in(uu, k):                                   # the largest size at which this texture triangle stays inside island k
            uu = np.array(uu); c = uu.mean(0)
            for s in (1, .92, .8, .65, .5, .35, .2, .1, .04):
                q = np.clip((bary @ (c + (uu - c) * s)) * res, 0, res - 1).astype(int)
                if (own[q[:, 1], q[:, 0]] == k).mean() > .985: return s, c + (uu - c) * s
            return 0, np.repeat(c[None], 3, 0)
        for lod, w in zip((1, 2), want[n]):
            m = decimated(o, w / len(T), 0, "x", keep=KEEP[n]); vs, ts, ns, us = [], [], [], []
            for f in m.F:
                P = [Vector(m.V[j]) for j in f]; fn = (P[1] - P[0]).cross(P[2] - P[0])
                if fn.length < 1e-9: continue
                fn.normalize(); c = sum(P, Vector()) / 3; mid = under(c, fn, isl_n); uu, nn = [], []
                for p_ in P:
                    tri = under(p_.lerp(c, .10), fn, isl_n); loc = p_.lerp(c, .10); same = isl[tri] == isl[mid]; uu.append(spot(tri if same else mid, p_)); b = _bary(loc, *[HV[j] for j in HT[tri]]); k = sum((Vector(N[tri, j].tolist()) * b[j] for j in range(3)), Vector()); nn.append(tuple(k.normalized() if k.length > .1 and k.dot(fn) > .15 else fn))
                box = np.array(uu); mean = box.mean(0); far = np.abs(box - mean).max(); lim = max((P[i] - P[(i + 1) % 3]).length for i in range(3)) * scale_of(U, V, T) * 1.6
                if far > lim: uu = [spot(mid, p_) for p_ in P]; box = np.array(uu); mean = box.mean(0); far = np.abs(box - mean).max(); uu = [mean + (q - mean) * min(1, lim / max(far, 1e-6)) for q in box]
                best = fit_in(uu, isl[mid])
                if best[0] < .99:                            # try the neighbors as well
                    for q in [c.lerp(p_, k_) for p_ in P for k_ in (.35, .7)]: m2 = under(q, fn, isl_n); best = max(best, fit_in([spot(m2, p_) for p_ in P], isl[m2]), key=lambda b_: b_[0])
                uu = best[1]; k = len(vs); vs += [tuple(p_) for p_ in P]; ts.append((k, k + 1, k + 2)); ns.append(nn); us.append(uu)
            ok = seen_outside(vs, ts); vs = [v for i, v in enumerate(vs) if ok[i // 3]]; ns = [q for q, k in zip(ns, ok) if k]; us = [q for q, k in zip(us, ok) if k]; ts = [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(len(ns))]
            g[f"v{lod}"], g[f"t{lod}"], g[f"n{lod}"], g[f"u{lod}"] = np.array(vs, np.float32), np.array(ts, np.int32), np.array(ns, np.float32), np.clip(np.array(us, np.float32), 0, 1); print(n, "lod", lod, len(ts), "triangles,", int((~ok).sum()), "hidden ones left out", flush=True)
        np.savez_compressed(p, **g)
KEEP = dict(manq_a=None, manq_b=None, bear=lambda p: .2 if p.z > .95 and p.y > .02 else 1)          # the bear's face loses fewer triangles
_scale = {}
def scale_of(U, V, T):
    """Texture units per meter."""
    k = id(U)
    if k not in _scale: e = np.linalg.norm(V[T[:, 0]] - V[T[:, 1]], axis=1); u = np.linalg.norm(U[:, 0] - U[:, 1], axis=1); _scale[k] = float(np.median(u[e > 1e-4] / e[e > 1e-4]))
    return _scale[k]

# ------------------------------------------------------------------------------------------------ painter (gen3d python)
def raster(uv, T, A, px):
    """Every texel: interpolated corner attributes A (t, 3, k). Returns (image (px, px, k), covered)."""
    out = np.zeros((px, px, A.shape[2]), np.float32); cov = np.zeros((px, px), bool); P = uv * px - .5
    for i in range(len(T)):
        a, b, c = P[i]; x0, y0 = np.floor(P[i].min(0)).astype(int) - 1; x1, y1 = np.ceil(P[i].max(0)).astype(int) + 1; x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(px - 1, x1), min(px - 1, y1); d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d; w0 = 1 - w1 - w2; e = -.75 / max(1, math.sqrt(abs(d))) * 2; m = (w0 >= e) & (w1 >= e) & (w2 >= e)
        if not m.any(): continue
        q = w0[m][:, None] * A[i, 0] + w1[m][:, None] * A[i, 1] + w2[m][:, None] * A[i, 2]; out[Y[m], X[m]] = q; cov[Y[m], X[m]] = True
    return out, cov
def paint(names):
    from PIL import Image, ImageFilter
    from scipy import ndimage as nd
    lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055); hx = lambda h: lin(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
    step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); noise = lambda sh, s, seed: nd.gaussian_filter(np.random.default_rng(seed).normal(size=sh), s, mode="wrap") * s * 3.5
    for n in names:
        sc, photo, h, sq, tris, px = S[n]; g = np.load(os.path.join(SRC, f"game_{n}.npz")); V, T, N, U = g["v0"], g["t0"], g["n0"], g["u0"]; ph = np.asarray(Image.open(os.path.join(WORK, photo)).convert("RGB")).astype(np.float32) / 255; H, W = ph.shape[:2]; fg = nd.binary_erosion(ph.min(-1) < .975, iterations=1); fg = nd.binary_fill_holes(fg); lab, k = nd.label(fg); fg = lab == 1 + np.argmax(nd.sum(fg, lab, range(1, k + 1)))
        ys, xs = np.nonzero(fg); bx = (xs.min(), xs.max(), ys.min(), ys.max()); inner = nd.binary_erosion(fg, iterations=5); ix = nd.distance_transform_edt(~inner, return_distances=False, return_indices=True); photo_ = lin(ph)[ix[0], ix[1]].copy()          # colors at the rim come from a little further inside
        lo, hi = V.min(0), V.max(0); A = np.concatenate([V[T], N], -1); I, cov = raster(U, T, A, px); Pz, Nn = I[..., :3], I[..., 3:]; Nn = Nn / np.maximum(np.linalg.norm(Nn, axis=-1, keepdims=True), 1e-6)
        ix_ = np.clip((hi[0] - Pz[..., 0]) / (hi[0] - lo[0]) * (bx[1] - bx[0]) + bx[0], 0, W - 1); iy_ = np.clip((hi[2] - Pz[..., 2]) / (hi[2] - lo[2]) * (bx[3] - bx[2]) + bx[2], 0, H - 1)          # texel -> photo
        samp = lambda im, x=ix_, y=iy_, o=1: np.stack([nd.map_coordinates(im[..., c], [y, x], order=o, mode="nearest") for c in range(im.shape[-1])], -1) if im.ndim == 3 else nd.map_coordinates(im, [y, x], order=o, mode="nearest")
        # what the camera of the photo saw: depth of the front
        Z = np.full((512, 512), -9., np.float32); q = np.stack([(hi[0] - V[:, 0]) / (hi[0] - lo[0]), (hi[2] - V[:, 2]) / (hi[2] - lo[2])], 1) * 511
        for t in T:
            p = q[t]; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int); a, b, c = p; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-9: continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d; m = (w1 >= -.01) & (w2 >= -.01) & (w1 + w2 <= 1.01); z = V[t[0], 1] * (1 - w1 - w2) + V[t[1], 1] * w1 + V[t[2], 1] * w2; m &= (X >= 0) & (Y >= 0) & (X < 512) & (Y < 512); Yy, Xx = Y[m], X[m]; Z[Yy, Xx] = np.maximum(Z[Yy, Xx], z[m])
        zz = nd.map_coordinates(Z, [(hi[2] - Pz[..., 2]) / (hi[2] - lo[2]) * 511, (hi[0] - Pz[..., 0]) / (hi[0] - lo[0]) * 511], order=0, mode="nearest"); seen = nd.gaussian_filter((Pz[..., 1] > zz - .035).astype(np.float32), 1.0); wf = step(.12, .55, Nn[..., 1]) * seen
        # regions of the photo, grown over the background
        Lm = ph @ np.array([.3, .59, .11]); r_, g_, b_ = ph[..., 0], ph[..., 1], ph[..., 2]; Yp, Xp = np.mgrid[0:H, 0:W]; R = np.zeros((H, W), np.uint8)
        def poly(pts):
            from PIL import ImageDraw
            im = Image.new("L", (W, H)); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255); return np.asarray(im) > 0
        if n == "manq_a":                                    # 1 head 2 jacket 3 vest 4 gloves 5 jeans 6 boots
            R[:] = 2; dark = nd.gaussian_filter(Lm, 2.0) < .56; mid = (Xp > 420) & (Xp < 610); R[(Yp > 160) & (Yp < 512) & dark & mid] = 3; R[(Yp > 478) & (Yp < 600) & (r_ > b_ * 1.25) & (Lm < .5) & ((Xp < 428) | (Xp > 590))] = 4; R[(Yp > 500) & (Yp <= 822) & (Xp > 415) & (Xp < 612)] = 5; R[(Yp > 495) & (b_ > r_ * 1.15) & (Lm < .7)] = 5; R[Yp > 818] = 6; R[Yp < 172] = 1; R[(Yp > 150) & (Yp < 176) & (Lm < .62) & mid] = 3; R[(Yp > 152) & (Yp < 176) & ((Xp < 474) | (Xp > 562))] = 2
            table = {1: ("#d9d6cd", .34), 2: ("#a8431a", .46), 3: ("#4d423e", .55), 4: ("#3a251b", .5), 5: ("#2a4166", .86), 6: ("#40291d", .52)}; back = {3: 2}
        elif n == "manq_b":                                  # 1 plastic 2 coat 3 scarf 4 boots
            f = lambda P: [(330 + x / .97, y / .971) for x, y in P]; R[:] = 2; R[Yp > 706] = 4; sf = poly(f([(141, 143), (152, 150), (172, 158), (196, 160), (212, 138), (232, 168), (232, 214), (212, 246), (196, 264), (194, 280), (217, 328), (226, 350), (233, 400), (246, 450), (260, 510), (252, 576), (236, 572), (204, 512), (192, 430), (184, 350), (174, 336), (150, 336), (116, 316), (124, 270), (146, 240), (120, 214), (116, 178)])); R[sf] = 3; R[Yp < 150] = 1; R[(Yp < 172) & (((Xp - 510) / 38) ** 2 + ((Yp - 108) / 56) ** 2 < 1)] = 1; R[(Yp > 494) & (Yp < 580) & ((Xp < 418) | (Xp > 606))] = 1
            table = {1: ("#dedbd3", .32), 2: ("#a5743f", .88), 3: ("#d3c5a8", .95), 4: ("#161514", .40)}; back = {3: 2}
        else:                                                # 1 fur 2 scarf 3 pads and snout 4 nose, eyes
            R[:] = 1; gr = nd.gaussian_filter((g_ > r_ * 1.12).astype(np.float32), 1.5) > .5; R[gr] = 2; pale = (nd.gaussian_filter(ph.max(-1) - ph.min(-1), 2) < .20) & (nd.gaussian_filter(Lm, 2) > .52); pale &= (((Xp - 505) / 100) ** 2 + ((Yp - 330) / 92) ** 2 < 1) | (((Xp - 330) / 112) ** 2 + ((Yp - 885) / 100) ** 2 < 1) | (((Xp - 735) / 112) ** 2 + ((Yp - 880) / 100) ** 2 < 1); R[pale] = 3; R[(Lm < .24) & (Yp < 340) & (Yp > 220) & (Xp > 420) & (Xp < 600)] = 4
            table = {1: ("#8d5a2e", .97), 2: ("#17503a", .95), 3: ("#c9b797", .80), 4: ("#1c1310", .30)}; back = {3: 1, 4: 1}
        if n == "bear":                                      # the painted eyes make room for glass ones
            eye = np.zeros((H, W), bool)
            for ex, ey in EYES: eye |= ((Xp - ex) / 27.) ** 2 + ((Yp - ey) / 25.) ** 2 < 1
            j = nd.distance_transform_edt(eye, return_distances=False, return_indices=True); q = photo_[j[0], j[1]]; q = np.stack([nd.gaussian_filter(q[..., k], 5) for k in range(3)], -1); photo_[eye] = q[eye]; R[eye] = 1
        R = nd.median_filter(R, 5); R = R[ix[0], ix[1]]; reg = nd.map_coordinates(R, [iy_, ix_], order=0, mode="nearest"); rb = reg.copy()
        for a, b in back.items(): rb[reg == a] = b
        if n == "manq_b": rb[(reg == 3) & (iy_ < 214)] = 3
        side = wf < .5; Rg = np.where(side & (Nn[..., 1] < .25), rb, reg)
        if n != "bear":
            cy, hw, hh = ((111, .098, 61) if n == "manq_a" else (108, .092, 57)); hd = V[(hi[2] - V[:, 2]) < .13 * h * .5]; ax = hd[:, :2].mean(0); rr = np.hypot(Pz[..., 0] - ax[0], (Pz[..., 1] - ax[1]) * .86); lim = np.sqrt(np.clip(1 - ((iy_ - cy) / hh) ** 2, 0, 1)) * hw + .010
            Rg[(Rg == 1) & (iy_ > cy + 14) & (iy_ < 260) & (rr > lim)] = 2 if n == "manq_a" else 3; Rg[(Rg != 1) & (iy_ < cy + hh * .95) & (rr < lim) & (Nn[..., 1] < .3)] = 1
            if n == "manq_b": Rg[(iy_ > 120) & (iy_ < 172) & (Rg == 2)] = 3; Rg[(iy_ > 158) & (iy_ < 214) & (Nn[..., 1] < .30) & (rr < .135)] = 3; Rg[(iy_ >= 214) & (iy_ < 300) & (Nn[..., 1] < .12) & (Rg == 3)] = 2
        if n == "bear": Rg[(Rg == 2) & (Nn[..., 1] < .1) & (iy_ > 480)] = 1; Rg[(iy_ > 385) & (iy_ < 452) & (abs(ix_ - 505) < 190) & (Nn[..., 1] < .25)] = 2
        # paint: every region has its color; the photo gives light and dark within the region, jeans and fur keep their own colors
        col = np.zeros((px, px, 3)); rough = np.full((px, px), .8); near = samp(photo_); fine = noise((px, px), 1.2, 3) * .05 + noise((px, px), 14, 4) * .05
        for r, (c, rg) in table.items():
            m = Rg == r
            if not m.any(): continue
            base = hx(c); rough[m] = rg; mk = (R == r) & fg; lum = photo_ @ np.array([.2126, .7152, .0722]); mean = np.median(lum[mk]) if mk.any() else .5; d = near @ np.array([.2126, .7152, .0722]) / max(mean, 1e-4)
            if (n, r) in (("manq_a", 5), ("manq_a", 6), ("bear", 1), ("bear", 2), ("bear", 3), ("bear", 4), ("manq_a", 4)):          # real colors in front; elsewhere the mean of the same height
                rows = np.zeros((H, 3)); cnt = mk.sum(1); [rows.__setitem__((slice(None), k), np.where(cnt > 6, (photo_[..., k] * mk).sum(1) / np.maximum(cnt, 1), np.nan)) for k in range(3)]; ok = ~np.isnan(rows[:, 0]); rows = np.stack([np.interp(np.arange(H), np.flatnonzero(ok), nd.gaussian_filter1d(rows[ok, k], 9)) for k in range(3)], 1); alt = np.stack([np.interp(iy_, np.arange(H), rows[:, k]) for k in range(3)], -1); f = near
                if n == "bear" and r == 1: q_ = photo_[mk]; lq = q_ @ np.array([.2126, .7152, .0722]); alt = alt * .30 + q_[(lq > np.quantile(lq, .5)) & (lq < np.quantile(lq, .85))].mean(0) * .70
                if n == "manq_a": wrong = step(.10, .22, near.min(-1)) * (1 - step(.10, .3, near.max(-1) - near.min(-1))); f = near * (1 - wrong[..., None]) + alt * wrong[..., None]          # white rims of the cuffs
            else: k = {1: .25, 2: .75, 3: .9, 4: .8}.get(r, .8) if n == "manq_b" else {1: .25, 2: .85, 3: .8}.get(r, .8); f = base * np.clip(d, .15, 1.7)[..., None] ** k; alt = np.broadcast_to(base * .92, f.shape)
            w = (wf * (reg == r))[..., None]; o = alt * (1 - w) + f * w; col[m] = o[m]
        if n == "bear":                                      # fur strands where the photo does not reach
            fr = np.asarray(Image.open(os.path.join(TEX, "dp_fur_a.png")).convert("RGB")).astype(np.float32) / 255; fl = lin(fr); fl = 1 + (fl / fl.mean((0, 1)) - 1) * .55; q = lambda a, b: np.stack([nd.map_coordinates(fl[..., k], [(-b * 2.2 % 1) * fr.shape[0], (a * 2.2 % 1) * fr.shape[1]], order=1, mode="wrap") for k in range(3)], -1); an = np.abs(Nn) ** 3; an /= an.sum(-1, keepdims=True) + 1e-6; tri = an[..., :1] * q(Pz[..., 1], Pz[..., 2]) + an[..., 1:2] * q(Pz[..., 0], Pz[..., 2]) + an[..., 2:3] * q(Pz[..., 0], Pz[..., 1]); m = (Rg == 1)[..., None] * (1 - wf[..., None]); col = col * (1 - m) + col * tri * m
        if n != "bear":                                      # weave for cloth away from the photo
            m = (Rg == (5 if n == "manq_a" else 2)); col[m] *= (1 + noise((px, px), .8, 7) * .10)[m][:, None]
        ao = np.asarray(Image.open(os.path.join(WORK, f"{n}_ao.png")).convert("L")).astype(np.float32)[::-1] / 255; md = nd.median_filter(ao, 31); ao = np.maximum(ao, np.where(ao < md * .55, md, 0)); ao = np.clip(ao, .30, 1); nm = Image.open(os.path.join(WORK, f"{n}_normal.png")).convert("RGB"); col *= (1 + fine)[..., None] * (.55 + .45 * ao[..., None] * 1.0 + 0) ** (1 - .45 * wf[..., None])
        e = nd.distance_transform_edt(~cov, return_distances=False, return_indices=True); fill = lambda a: a[e[0], e[1]]; col, rough, ao = fill(np.clip(col, 0, 1)), fill(rough), fill(ao)
        orm = np.stack([np.clip(ao * 1.02, 0, 1), np.clip(rough + noise((px, px), 2.0, 9) * .03, .04, 1), np.zeros((px, px))], -1); out = "dp_" + n; to8 = lambda a: Image.fromarray((np.clip(a, 0, 1)[::-1] * 255 + .5).astype(np.uint8))
        to8(srgb(col)).save(os.path.join(TEX, out + "_a.png")); to8(orm).save(os.path.join(TEX, out + "_orm.png")); q = np.asarray(nm).astype(np.float32) / 127.5 - 1; bad = nd.gaussian_filter((q[..., 2] < .35).astype(np.float32), 1.5)[..., None]; bad = np.clip(bad * 3, 0, 1); q = q * (1 - bad) + np.array([0, 0, 1.]) * bad; q /= np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-4); Image.fromarray(((q * .5 + .5) * 255 + .5).astype(np.uint8)).save(os.path.join(TEX, out + "_n.png")); print(out, "painted, texels used %.0f %%" % (cov.mean() * 100), flush=True)

# ------------------------------------------------------------------------------------------------ Blender: write the meshes
def meshes():
    from depts_kit import MB, front, publish, run
    def part(mb, n, wet=0):
        g = np.load(os.path.join(SRC, f"game_{n}.npz")); i = mb.lod; V, T, N, U = (g[f"{k}{i}"] for k in "vtnu"); mb.add([tuple(map(float, v)) for v in V], [tuple(map(int, t)) for t in T], [[tuple(map(float, q)) for q in u] for u in U], "dp_" + n, 180, normals=[[tuple(map(float, q)) for q in c] for c in N])
    def manq(n):
        def fn(mb):
            mb.dirt = .1
            with mb.at((0, 0, .013)): part(mb, n)
            w, d = (.29, .19) if n == "manq_a" else (.18, .18); q = .03; mb.extrude([(-w + q, -d), (w - q, -d), (w, -d + q), (w, d - q), (w - q, d), (-w + q, d), (-w, d - q), (-w, -d + q)], 0, .013, "@metal:steel", bev=.003)
        return fn
    def bear(mb):
        part(mb, "bear"); g = np.load(os.path.join(SRC, "game_bear.npz")); V = g["v0"]; lo, hi = V.min(0), V.max(0); bx = (126, 896, 53, 969)
        for ex, ey in EYES:
            x, z = hi[0] - (ex - bx[0]) / (bx[1] - bx[0]) * (hi[0] - lo[0]), hi[2] - (ey - bx[2]) / (bx[3] - bx[2]) * (hi[2] - lo[2]); near = V[(np.hypot(V[:, 0] - x, V[:, 2] - z) < .045)]; y = float(np.sort(near[:, 1])[-max(3, len(near) // 3):].mean())
            with mb.at((float(x), y - .004, float(z)), (-90, 0, 0)): mb.rev([(.030, -.012), (.029, .004), (.022, .017), (.011, .0245), (0, .027)], "@wet:black", 14 if mb.lod == 0 else 7, smooth=90)
        with mb.at((0, .575, .008), (14, 0, 0)):              # the price stands between its feet
            mb.box(-.205, .205, -.010, 0, 0, .31, "@m_white", faces="xXyzZ"); front(mb, "dc_bear", 0, .004, .0008, w=.40)
            if mb.lod < 2: mb.box(-.02, .02, -.16, -.01, 0, .008, "@m_white")
    L = lambda fn: [(lambda m: (fn(m), m)[1])(MB(i, 1)) for i in range(3)]
    run(dict(mannequin_a=lambda: publish("mannequin_a", L(manq("manq_a")), dist=(8, 18, 1e9), ao_len=.25), mannequin_b=lambda: publish("mannequin_b", L(manq("manq_b")), dist=(8, 18, 1e9), ao_len=.25), plush_giant=lambda: publish("plush_giant", L(bear), dist=(9, 20, 1e9), ao_len=.30)))
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if a[:1] == ["bake"]: bake(a[1:] or list(S))
    elif a[:1] == ["lods"]: lods(a[1:] or list(S))
    elif a[:1] == ["paint"]: paint(a[1:] or list(S))
    else: meshes()
