"""Attack dog, step 8 (Blender): joins skin, mouth, eyes, fur cards and harness and writes data/mesh/chr_dog.bfm with three levels of detail and data/anim/dog.bfs.
  blender -b --factory-startup -P dog_export.py -- <work folder>        then: dog_anim.py (clips), set_materials.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree
import bl_util as bu, dog_rig as R
bx = bu.bx; w = bu.args()[0]; bx.reset(); names = R.NAMES; load = lambda n: np.load(os.path.join(w, n + ".npz")); unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
sk, mo, ca, ge, gw = (load(n) for n in ("skin", "mouth", "cards", "gear", "gear_w")); ZM = [str(z) for z in mo["zones"]]
MATS = ["dog_fur", "dog_mouth", "dog_eye", "dog_cards", "dog_gear"]


def split(f, *per_corner):
    """Quads (a triangle repeats its last corner) -> triangles, corner data follows."""
    a = f[:, 2] != f[:, 3]; g = lambda q: np.concatenate([q[:, [0, 1, 2]], q[a][:, [0, 2, 3]]]); t = g(f); ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); return [t[ok]] + [g(q)[ok] for q in per_corner]
def vnormals(v, t):
    n = np.zeros_like(v); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); [np.add.at(n, t[:, k], fn) for k in range(3)]; return unit(n)
class Part:
    """v, t, uv per corner, n per corner, w per vertex, material index per triangle"""
    def __init__(s, v, t, uv, n, W, m): s.v, s.t, s.uv, s.n, s.W, s.m = np.asarray(v, float), np.asarray(t, int), np.asarray(uv, float), np.asarray(n, float), np.asarray(W, float), np.full(len(t), m)
    def pick(s, keep): return Part.raw(s.v, s.t[keep], s.uv[keep], s.n[keep], s.W, s.m[keep])
    @staticmethod
    def raw(v, t, uv, n, W, m): p = Part.__new__(Part); p.v, p.t, p.uv, p.n, p.W, p.m = v, t, uv, n, W, m; return p


def reduce(p, ratio, sharp=None):
    """Collapse with Blender, then take the shading normals from the full mesh (or from the angle between faces for hard parts)."""
    o = bu.mesh("tmp", p.v, p.t); me = o.data; me.uv_layers.new(name="UVMap").data.foreach_set("uv", p.uv.astype(np.float32).ravel()); me.attributes.new("m", 'INT', 'FACE').data.foreach_set("value", p.m.astype(np.int32)); gs = [o.vertex_groups.new(name=n) for n in names]
    for i, g in enumerate(gs):
        idx = np.flatnonzero(p.W[:, i] > 1e-4)
        for k in idx: g.add([int(k)], float(p.W[k, i]), 'REPLACE')
    d = o.modifiers.new("d", 'DECIMATE'); d.ratio = ratio; d.use_collapse_triangulate = True; bu.apply_mods(o); me = o.data; me.calc_loop_triangles(); v = bu.verts(o).astype(float); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); L = np.empty(len(t), np.int32); me.loop_triangles.foreach_get("loops", L); pi = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("polygon_index", pi)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)[L].reshape(-1, 3, 2); m = np.empty(len(me.polygons), np.int32); me.attributes["m"].data.foreach_get("value", m); t = t.reshape(-1, 3); W = np.zeros((len(v), len(names)))
    for x in me.vertices:
        for g in x.groups: W[x.index, g.group] = g.weight
    top = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, top, 0, 1); W /= np.maximum(W.sum(1, keepdims=True), 1e-9); fn = unit(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])); ok = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) > 1e-10; t, uv, fn, m = t[ok], uv[ok], fn[ok], m[pi][ok]
    if sharp is None:                                      # smooth skin: the normal of the nearest spot on the full mesh that faces the same way
        nv = np.zeros_like(p.v); cnt = np.zeros(len(p.v)); [np.add.at(nv, p.t[:, k], p.n[:, k]) for k in range(3)]; nv = unit(nv); own = vnormals(v, t); kd = KDTree(len(p.v)); [kd.insert(Vector(q), i) for i, q in enumerate(p.v)]; kd.balance(); n = own.copy()
        for i, q in enumerate(v):
            c = [j for _, j, _ in kd.find_n(Vector(q), 6)]; s = nv[c] @ own[i]; k = np.exp(-(np.linalg.norm(p.v[c] - q, axis=1) / .004)**2) * (s > .5); n[i] = unit((nv[c] * k[:, None]).sum(0)) if k.sum() > 1e-6 else own[i]
        nc = n[t]
    else:                                                  # hard parts: corners share a normal with neighbours within the angle
        ar = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1); nc = np.zeros((len(t), 3, 3)); by = [[] for _ in v]; [by[a].append(i) for i, q in enumerate(t) for a in q]; c = np.cos(np.radians(sharp))
        for i, q in enumerate(t):
            for k, a in enumerate(q): j = [x for x in by[a] if fn[x] @ fn[i] > c]; nc[i, k] = unit((fn[j] * ar[j][:, None]).sum(0))
    bpy.data.objects.remove(o, do_unlink=True); return Part.raw(v, t, uv, nc, W, m)


def join(name, parts):
    b = np.cumsum([0] + [len(p.v) for p in parts]); v = np.concatenate([p.v for p in parts]); t = np.concatenate([p.t + k for p, k in zip(parts, b)]); uv = np.concatenate([p.uv for p in parts]); n = np.concatenate([p.n for p in parts]); W = np.concatenate([p.W for p in parts]); m = np.concatenate([p.m for p in parts])
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], t.tolist()); o = bu.link(bpy.data.objects.new(name, me)); assert len(me.polygons) == len(t); [me.materials.append(bu.flat_mat(k)) for k in MATS]; me.polygons.foreach_set("material_index", m.astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(t), bool)); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel()); gs = [o.vertex_groups.new(name=k) for k in names]
    for i, g in enumerate(gs):
        for k in np.flatnonzero(W[:, i] > 1e-4): g.add([int(k)], float(W[k, i]), 'REPLACE')
    me.normals_split_custom_set(unit(n).reshape(-1, 3).tolist()); print(f"[dog] {name}: {len(t)} tris", {MATS[k]: int((m == k).sum()) for k in range(len(MATS))}); return o


# ------------------------------------------------------------------ full detail
v = sk["v"].astype(float); t, uv = split(sk["f"], sk["uv"]); n = vnormals(v, t); t, uv = split(sk["f"][~sk["hide"]], sk["uv"][~sk["hide"]]); skin = Part(v, t, uv, n[t], sk["w"], 0)
v = mo["v"].astype(float); zf = mo["zone"]; t, uv, z = split(mo["f"], mo["uv"], np.repeat(zf[:, None], 4, 1)); z = z[:, 0]; n = vnormals(v, t); ey = z == ZM.index("eye"); mouth = Part(v, t, uv, n[t], mo["w"], 1); mouth.m[ey] = 2; zone = z
t = np.concatenate([ca["f"][:, [0, 1, 2]], ca["f"][:, [0, 2, 3]]]); ci = np.tile(np.arange(len(ca["f"])), 2) % (len(ca["f"]) // 2); cards = Part(ca["v"], t, ca["uv"][t], ca["n"][t], ca["w"], 3); gear = Part(ge["v"], ge["t"], ge["uv"], ge["n"], gw["w"], 4)
def some_cards(step, grow):
    """Every step-th card, wider, so that the outline keeps its thickness."""
    k = ci % step == 0; c = cards.pick(k); q = c.v.reshape(-1, 6, 3).copy(); mid = (q[:, 0::2] + q[:, 1::2]) / 2; q[:, 0::2] = mid + (q[:, 0::2] - mid) * grow; q[:, 1::2] = mid + (q[:, 1::2] - mid) * grow; c.v = q.reshape(-1, 3); return c
zi = lambda *a: np.isin(zone, [ZM.index(x) for x in a]); eye = zi("eye"); drool, claw = zi("drool"), zi("claw")
LOD = [join("dog0", [skin, mouth, cards, gear]),
       join("dog1", [reduce(skin, .40), reduce(mouth.pick(~drool & ~claw & ~eye), .30), reduce(mouth.pick(eye), .45), some_cards(2, 1.45), reduce(gear, .42, 50)]),
       join("dog2", [reduce(skin, .135), reduce(mouth.pick(zi("lining", "palate", "tongue", "throat", "gum_u", "gum_l")), .11), reduce(mouth.pick(eye), .25), reduce(gear, .13, 50)])]
# ------------------------------------------------------------------ write
arm = R.build_armature(); bx.export_skeleton(arm, "dog"); led = np.isin(ge["zone"], [[str(k) for k in ge["zones"]].index("led")]); lp = ge["v"][ge["t"][led]].reshape(-1, 3).mean(0); tip = ge["v"][ge["v"][:, 2] > .5]; tip = tip[np.argmin(tip[:, 1] - tip[:, 2] * 2)]
S = [bx.socket("mouth", (0, .535, .625)), bx.socket("lamp", tuple(map(float, lp))), bx.socket("back", (0, -.010, .690))]; B = {"mouth": "head", "lamp": "neck_02", "back": "spine_02"}; it = iter(LOD); orig = bx._eval_mesh; bx._eval_mesh = lambda o, r, a: orig(next(it), 1.0, a)
bx.export_mesh(LOD[0], "chr_dog", lods=[(1.0, 9), (.5, 22), (.2, 1e9)], armature=arm, skeleton="dog", sockets=S, socket_bones=B)
