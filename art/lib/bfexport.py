"""Black Friday - Blender -> engine exporter. Use from any art script run with:  blender -b --factory-startup -P script.py
Conventions: Blender is Z up; build things facing +Y (gun barrels point to +Y). Units are meters. The game is Y up, forward -Z.
  import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")); import bfexport as bx
  bx.export_mesh(obj_or_list, "prop_cart", lods=[(1.0, 12), (0.4, 30), (0.12, 1e9)])          rigid mesh with automatic LODs
  bx.export_mesh(body, "chr_base", armature=arm, skeleton="human", lods=...)                   skinned (vertex groups named like bones)
  bx.export_skeleton(arm, "human"); bx.export_clips(arm, "human", [(action, "run_f", True, 3.1), ...])   clip = (action, name, loop, stride_m)
Sockets: empties named SOCKET_<name> parented to (or passed with) the object; the empty's +Y is forward, +Z is up.
UV layers: first layer = material UV, layer named "LM" = lightmap UV (unwrapped, no overlaps, inside 0..1).
Color attribute "Col" (optional): R = AO, G = dirt/wear, B = wetness/paint mask; defaults to 1,0,0."""
import bpy, bmesh, struct, os, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA = os.path.join(ROOT, "data")
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))          # blender -> game
CI = C.inverted()
C3 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], np.float64)

def _oct(n):
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    s = np.abs(n).sum(1, keepdims=True); p = n[:, :2] / s
    neg = n[:, 2] < 0; q = (1 - np.abs(p[:, ::-1])) * np.where(p >= 0, 1.0, -1.0); p[neg] = q[neg]
    return np.round(np.clip(p, -1, 1) * 32767).astype(np.int16)

def _eval_mesh(ob, ratio, armature):
    """Evaluated, triangulated copy of the mesh in armature/world space with modifiers applied (armature modifiers off)."""
    off = [m for m in ob.modifiers if m.type == 'ARMATURE' and m.show_viewport]
    for m in off: m.show_viewport = False
    dec = None
    if ratio < 0.999:
        dec = ob.modifiers.new("bx_dec", 'DECIMATE'); dec.ratio = ratio; dec.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    if dec: ob.modifiers.remove(dec)
    for m in off: m.show_viewport = True
    mw = (armature.matrix_world.inverted() @ ob.matrix_world) if armature else ob.matrix_world.copy()
    me.transform(mw)
    if mw.determinant() < 0: me.flip_normals()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-12], context='FACES_ONLY'); bm.to_mesh(me); bm.free()
    return me

def _corners(ob, me, bones):
    """Per-corner attribute table + material slot per triangle."""
    if not me.uv_layers: me.uv_layers.new(name="UVMap")
    lm = me.uv_layers.get("LM"); base = next((l for l in me.uv_layers if l.name != "LM"), me.uv_layers[0])
    me.calc_tangents(uvmap=base.name)
    nl = len(me.loops); g = lambda src, attr, n, t=np.float32: (lambda a: (src.foreach_get(attr, a), a)[1])(np.empty(nl * n, t)).reshape(nl, n) if n > 1 else (lambda a: (src.foreach_get(attr, a), a)[1])(np.empty(nl, t))
    vi = g(me.loops, "vertex_index", 1, np.int32); nrm = g(me.loops, "normal", 3); tan = g(me.loops, "tangent", 3); sgn = g(me.loops, "bitangent_sign", 1)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    uv0 = g(base.data, "uv", 2).copy(); uv1 = g(lm.data, "uv", 2).copy() if lm else np.zeros((nl, 2), np.float32)
    uv0[:, 1] = 1 - uv0[:, 1]; uv1[:, 1] = 1 - uv1[:, 1]
    col = np.tile(np.array([[255, 0, 0]], np.uint8), (nl, 1)); ca = me.color_attributes.get("Col")
    if ca:
        src = np.empty(len(ca.data) * 4, np.float32); ca.data.foreach_get("color", src); src = src.reshape(-1, 4)
        src = src if ca.domain == 'CORNER' else src[vi]; col = np.round(np.clip(src[:, :3], 0, 1) * 255).astype(np.uint8)
    skin = None
    if bones is not None:
        gi = {vg.index: bones[vg.name] for vg in ob.vertex_groups if vg.name in bones}
        J = np.zeros((len(me.vertices), 4), np.uint8); Wt = np.zeros((len(me.vertices), 4), np.uint8)
        for v in me.vertices:
            w = sorted(((e.weight, gi[e.group]) for e in v.groups if e.group in gi and e.weight > 1e-4), reverse=True)[:4]
            if not w: w = [(1.0, 0)]
            t = sum(x[0] for x in w); q = [int(round(x[0] / t * 255)) for x in w]; q[0] += 255 - sum(q)
            for k, (ww, jj) in enumerate(w): J[v.index, k] = jj; Wt[v.index, k] = max(0, min(255, q[k]))
        skin = np.concatenate([J, Wt], 1)[vi]
    mats = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mats)
    names = [(m.name if m else "default") for m in me.materials] or ["default"]
    area = sum(p.area for p in me.polygons)
    return dict(pos=(co @ C3.T.astype(np.float32))[vi], nrm=nrm @ C3.T, tan=tan @ C3.T, sgn=sgn, uv0=uv0, uv1=uv1, col=col, skin=skin, mats=mats, names=names, area=area, lm=lm is not None)

def bone_order(arm):
    out = []
    def walk(b): out.append(b); [walk(c) for c in b.children]
    for b in arm.data.bones:
        if b.parent is None: walk(b)
    return out

def _find_sockets(objs, extra):
    s = list(extra or [])
    for o in objs: s += [c for c in o.children_recursive if c.type == 'EMPTY' and c.name.startswith("SOCKET_")]
    seen, r = set(), []
    for e in s:
        n = e.name[7:].split(".")[0]
        if n not in seen: seen.add(n); r.append((n, e))
    return r

def export_mesh(objs, name, lods=((1.0, 1e9),), armature=None, skeleton="", sockets=None, socket_bones=None, center=None):
    objs = list(objs) if isinstance(objs, (list, tuple)) else [objs]
    bones = {b.name: i for i, b in enumerate(bone_order(armature))} if armature else None
    V = []; idx_all = []; lod_rec = []; subs = []; lm_any = False; area0 = 0; base_v = 0; nidx = 0
    for li, (ratio, dist) in enumerate(lods):
        parts = {}; tabs = []
        for o in objs:
            me = _eval_mesh(o, ratio, armature); t = _corners(o, me, bones); bpy.data.meshes.remove(me); tabs.append(t)
            lm_any |= t["lm"]; area0 += t["area"] if li == 0 else 0
        rows = []; tri_mat = []
        for t in tabs:
            n = len(t["pos"]); r = np.zeros(n, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2), ("c", "u1", 4), ("s", "u1", 8)])
            r["p"] = np.round(t["pos"], 6); r["n"] = _oct(t["nrm"].astype(np.float64)); r["t"] = _oct(t["tan"].astype(np.float64)); r["u0"] = np.round(t["uv0"], 6); r["u1"] = np.round(np.clip(t["uv1"], 0, 1) * 65535).astype(np.uint16)
            r["c"][:, :3] = t["col"]; r["c"][:, 3] = np.where(t["sgn"] >= 0, 255, 0); 
            if t["skin"] is not None: r["s"] = t["skin"]
            rows.append(r); tri_mat += [t["names"][min(m, len(t["names"]) - 1)] for m in t["mats"]]
        r = np.concatenate(rows); u, inv = np.unique(r.view(np.dtype((np.void, r.dtype.itemsize))).reshape(-1), return_inverse=True); inv = inv.reshape(-1)
        first = np.full(len(u), len(r), np.int64); np.minimum.at(first, inv, np.arange(len(r))); order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order))
        verts = r[first[order]]; tri = rank[inv].reshape(-1, 3); tri_mat = np.array(tri_mat); start = len(subs)
        for m in sorted(set(tri_mat.tolist())):
            t = tri[tri_mat == m] + base_v; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
            if len(t): subs.append((nidx, t.size, m)); idx_all.append(t.astype(np.uint32).reshape(-1)); nidx += t.size
        V.append(verts); base_v += len(verts); lod_rec.append((start, len(subs) - start, float(min(dist, 1e9))))
    V = np.concatenate(V); I = np.concatenate(idx_all); lo = V["p"].min(0); hi = V["p"].max(0)
    if center is not None: raise ValueError("move the object origin instead of passing center")
    flags = (1 if armature else 0) | (2 if lm_any else 0) | 8
    socks = []
    for n, e in _find_sockets(objs, sockets):
        m = C @ (((armature.matrix_world.inverted() @ e.matrix_world) if armature else e.matrix_world)) @ CI; b = -1
        if armature and socket_bones and n in socket_bones:
            b = bones[socket_bones[n]]; bm = C @ armature.data.bones[socket_bones[n]].matrix_local @ CI; m = bm.inverted() @ m
        q = m.to_quaternion().normalized(); t = m.to_translation(); socks.append((n, b, tuple(t), (q.x, q.y, q.z, q.w)))
    path = os.path.join(DATA, "mesh", name + ".bfm"); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<7I", 0x334D4642, flags, len(V), len(I), len(lod_rec), len(subs), len(socks))); f.write(struct.pack("<8f", *lo, *hi, area0, 0.7)); f.write(skeleton.encode()[:31].ljust(32, b"\0"))
        for a, b, d in lod_rec: f.write(struct.pack("<IIf", a, b, d))
        for a, b, m in subs: f.write(struct.pack("<II", a, b)); f.write(m.split(".0")[0].encode()[:47].ljust(48, b"\0"))
        for n, b, t, q in socks: f.write(n.encode()[:31].ljust(32, b"\0")); f.write(struct.pack("<i3f4f", b, *t, *q))
        s = np.zeros(len(V), dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)])
        for k in s.dtype.names: s[k] = V[k]
        f.write(s.tobytes()); f.write(V["c"].tobytes())
        if armature: f.write(V["s"].tobytes())
        f.write(I.tobytes())
    tri0 = sum(c for _, c, _ in subs[:lod_rec[0][1]]) // 3
    print(f"[bx] mesh {name}: {len(V)} verts, tris per LOD {[sum(c for _, c, _ in subs[a:a+n]) // 3 for a, n, _ in lod_rec]}, {len(socks)} sockets, size {np.round(hi - lo, 3).tolist()} m, materials {sorted(set(m for _, _, m in subs))}")
    return tri0

def _g(m): return C @ m @ CI

def export_skeleton(arm, name):
    bs = bone_order(arm); ix = {b.name: i for i, b in enumerate(bs)}; path = os.path.join(DATA, "anim", name + ".bfs"); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<II", 0x31534642, len(bs)))
        for b in bs:
            m = _g(b.matrix_local); l = (_g(b.parent.matrix_local).inverted() @ m) if b.parent else m; t = l.to_translation(); q = l.to_quaternion().normalized(); inv = m.inverted()
            f.write(b.name.encode()[:31].ljust(32, b"\0")); f.write(struct.pack("<i3f4f", ix[b.parent.name] if b.parent else -1, *t, q.x, q.y, q.z, q.w)); f.write(struct.pack("<16f", *[inv[r][c] for c in range(4) for r in range(4)]))
    print(f"[bx] skeleton {name}: {len(bs)} bones")

def export_clips(arm, name, clips, fps=30):
    """clips: list of (action or None for current, clip_name, loop, stride_m[, (start, end)])."""
    bs = bone_order(arm); recs = []; frames = []; total = 0; sc = bpy.context.scene
    for c in clips:
        act, cn, loop, stride = c[:4]
        if act is not None:
            arm.animation_data_create(); arm.animation_data.action = act
            if hasattr(arm.animation_data, "action_slot") and act.slots and arm.animation_data.action_slot is None: arm.animation_data.action_slot = act.slots[0]
        a, b = c[4] if len(c) > 4 else (int(act.frame_range[0]), int(act.frame_range[1]))
        F = np.zeros((b - a + 1, len(bs)), dtype=[("r", "<i2", 4), ("t", "<f4", 3)]); prev = {}
        for fi, fr in enumerate(range(a, b + 1)):
            sc.frame_set(fr); mats = {p.name: _g(p.matrix) for p in arm.pose.bones}
            for bi, bo in enumerate(bs):
                l = (mats[bo.parent.name].inverted() @ mats[bo.name]) if bo.parent else mats[bo.name]; q = l.to_quaternion().normalized()
                if bi in prev and prev[bi].dot(q) < 0: q.negate()
                prev[bi] = q; F[fi, bi]["r"] = [int(round(max(-1, min(1, v)) * 32767)) for v in (q.x, q.y, q.z, q.w)]; F[fi, bi]["t"] = tuple(l.to_translation())
        recs.append((cn, b - a + 1, fps, 1 if loop else 0, total, stride)); frames.append(F.tobytes()); total += b - a + 1
    path = os.path.join(DATA, "anim", name + ".bfa"); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x31414642, len(recs), len(bs)))
        for cn, n, fp, fl, ff, st in recs: f.write(cn.encode()[:31].ljust(32, b"\0")); f.write(struct.pack("<IfIIf", n, fp, fl, ff, st))
        for x in frames: f.write(x)
    print(f"[bx] clips {name}: " + ", ".join(f"{r[0]}({r[1]}f)" for r in recs))

# ---------------------------------------------------------------- small helpers most scripts want
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.system = 'METRIC'
def use_gpu(samples=64, denoise=True):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    s.cycles.device = 'GPU'; s.cycles.samples = samples; s.cycles.use_denoising = denoise
def socket(name, loc, parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new("SOCKET_" + name, None); bpy.context.scene.collection.objects.link(e); e.location = loc; e.rotation_euler = rot; e.empty_display_size = .03
    if parent: e.parent = parent; e.matrix_parent_inverse = parent.matrix_world.inverted()
    return e
def lightmap_uv(ob, margin=0.004, angle=66):
    """Adds the 'LM' UV layer: unique, non-overlapping charts packed in 0..1."""
    me = ob.data; act = me.uv_layers.active.name if me.uv_layers else None
    if not me.uv_layers: me.uv_layers.new(name="UVMap"); act = "UVMap"
    lm = me.uv_layers.get("LM") or me.uv_layers.new(name="LM"); me.uv_layers.active = lm
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.active = me.uv_layers[act]
