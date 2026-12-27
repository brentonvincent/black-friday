"""Attack dog, step 3 (Blender): skin weights and texture layout of the clean mesh.   blender -b --factory-startup -P dog_skin.py -- <work folder>
in: low.npz   out: skin.npz (v, f quads, uv per corner, w weights, bones, label, hide)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import bl_util as bu, dog_rig as R, dog_layout as L
w_ = bu.args()[0]; bu.bx.reset(); a = np.load(os.path.join(w_, "low.npz")); v, f = a["v"].astype(float), a["f"]; nv = len(v); polys = [list(q) if len(set(q)) == 4 else list(dict.fromkeys(q)) for q in f.tolist()]
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

# ------------------------------------------------------------------ weights
arm = R.build_armature(); own = ["jaw", "tongue_01", "tongue_02", "ear_l", "ear_r", "lip_l", "lip_r", "rib_l", "rib_r", "belly"]
for b in own: arm.data.bones[b].use_deform = False
o = bu.mesh("skin", v * 1.0, polys); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm; print("[skin] heat", bpy.ops.object.parent_set(type='ARMATURE_AUTO'))
names = R.NAMES; W = np.zeros((nv, len(names))); gi = {g.index: names.index(g.name) for g in o.vertex_groups if g.name in names}
for x in o.data.vertices:
    for g in x.groups: W[x.index, gi[g.group]] = g.weight
print("[skin] without weight", int((W.sum(1) < 1e-4).sum())); E = np.array([e.vertices[:] for e in o.data.edges])
from mathutils.kdtree import KDTree
kd = KDTree(nv); [kd.insert(p, i) for i, p in enumerate(v)]; kd.balance(); mir = np.array([kd.find((-p[0], p[1], p[2]))[1] for p in v]); assert (np.abs(v[mir] - v * [-1, 1, 1]) < 1e-5).all()
swap = np.array([names.index(n[:-1] + {"l": "r", "r": "l"}[n[-1]]) if n[-2:] in ("_l", "_r") else i for i, n in enumerate(names)]); sym = lambda W: (W + W[mir][:, swap]) / 2
deg = np.bincount(E.ravel(), minlength=nv).astype(float)
def spread(W, n, k=.5):
    for _ in range(n): s = np.zeros_like(W); np.add.at(s, E[:, 0], W[E[:, 1]]); np.add.at(s, E[:, 1], W[E[:, 0]]); W = W * (1 - k) + k * s / deg[:, None]
    return W
lone = W.sum(1) < 1e-4
for _ in range(60):                                        # vertices the heat never reached take over their neighbours' weights
    if not lone.any(): break
    s = spread(W, 1, 1.0); W[lone] = s[lone]; lone = W.sum(1) < 1e-4
W /= W.sum(1, keepdims=True); W = spread(sym(W), 3); ix = names.index; x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
# a hanging tail must not pull the thighs, and the head is one hard piece
head = [ix("head"), ix("neck_02"), ix("neck")]; hs = W[:, head].sum(1); q = (y - .372) * .982 + (z - .645) * -.19; skull = ss((y - .345) * .75 + (z - .690) * .66, -.045, .012) * (hs > .3); W[:, ix("head")] += (W[:, ix("neck_02")] + W[:, ix("neck")]) * skull; W[:, [ix("neck_02"), ix("neck")]] *= (1 - skull)[:, None]
J = a["jaw"] * (hs > .3); jaw = names.index("jaw"); take = J[:, None] * W; W = W - take; W[:, jaw] += take.sum(1)
def grab(name, amount):                                    # moves a share of every vertex' weight to one more bone
    amount = np.clip(amount, 0, 1); t = amount[:, None] * W; W[:] = W - t; W[:, ix(name)] += t.sum(1)
right = v[:, 0] > 0
for s, m in (("r", right), ("l", ~right)):
    ear = ss(z, .742, .782) * ss(x, .026, .040) * (y < .425) * (y > .315); grab(f"ear_{s}", ear * m)
    d = np.sqrt(((y - .492) / .036)**2 + ((z - (.662 - .06 * np.abs(y - .500))) / .0155)**2 + ((x - .021) / .020)**2); up = (z > .640 - .35 * np.maximum(.46 - y, 0)); grab(f"lip_{s}", .85 * np.exp(-d**2) * m * up * (J < .2))
    d = np.sqrt(((y - .040) / .085)**2 + ((z - .455) / .085)**2); grab(f"rib_{s}", .42 * np.exp(-d**2) * m * (x > .05) * ss(x, .04, .085) * (W[:, [ix(f"{b}_{k}") for b in ("scapula", "upperarm", "forearm") for k in "lr"]].sum(1) < .4))
grab("belly", .5 * np.exp(-((y + .070) / .07)**2 - ((z - .385) / .05)**2) * (np.abs(v[:, 0]) < .075) * (W[:, [ix(f"{b}_{k}") for b in ("thigh", "calf") for k in "lr"]].sum(1) < .4))
W = sym(W); keep = np.argsort(-W, 1)[:, :4]; m = np.zeros_like(W, bool); np.put_along_axis(m, keep, True, 1); W = np.where(m & (W > .004), W, 0); W /= W.sum(1, keepdims=True)

# ------------------------------------------------------------------ texture layout: seams where nobody looks (under collar and vest, belly line, inside of the legs)
for m_ in list(o.modifiers): o.modifiers.remove(m_)
o.parent = None; me = o.data; fc = np.array([v[q].mean(0) for q in polys]); fn = np.array([p.normal[:] for p in me.polygons]); vn = np.array([p.normal[:] for p in me.vertices]); tail = W[:, [ix(f"tail_0{i}") for i in range(1, 6)]].sum(1); ft = np.array([tail[q].mean() for q in polys]); side = np.where(fc[:, 0] > 0, 1, -1)
TORSO, HEAD, EAR, FORE, HIND, SOLE, TAIL = range(7); lab = np.zeros(len(polys), int); lab[(fc - L.COLLAR_C) @ L.COLLAR_N > 0] = HEAD; lab[(fc[:, 2] > .752) & (np.abs(fc[:, 0]) > .042) & (fc[:, 1] < .41)] = EAR; lab[(fc[:, 2] < .335) & (fc[:, 1] > .075) & (np.abs(fc[:, 0]) > .042)] = FORE; lab[(fc[:, 2] < .305) & (fc[:, 1] < -.10) & (ft < .5)] = HIND; lab[(ft > .5)] = TAIL; lab[(fc[:, 2] < .010) & (fn[:, 2] < -.75)] = SOLE
ef = {}
for i, q in enumerate(polys):
    for a_, b_ in zip(q, q[1:] + q[:1]): ef.setdefault((min(a_, b_), max(a_, b_)), []).append(i)
key = lab * 2 + (np.isin(lab, (EAR, FORE, HIND, SOLE)) & (side < 0)); 
for _ in range(3):                                         # even borders: a face goes with the majority of its neighbours
    nb = [[] for _ in polys]; [(nb[c[0]].append(key[c[1]]), nb[c[1]].append(key[c[0]])) for c in ef.values() if len(c) == 2]; key = np.array([max(set(n), key=n.count) if n.count(max(set(n), key=n.count)) >= 3 else k for n, k in zip(nb, key)])
lab = key // 2; seam = {e for e, c in ef.items() if len(c) == 2 and key[c[0]] != key[c[1]]}; ends = lambda k1: {i for e in seam for i in e if any(key[c] == k1 for c in ef[e])}
from scipy_free import shortest
def path(region, src, dst, like):
    """Cheapest way along edges of a region; like(normal) in 0..1 says where the cut is welcome."""
    ed = [e for e, c in ef.items() if all(r in region for r in key[c])]; cost = [np.linalg.norm(v[a] - v[b]) * (1 + 5 * (1 - np.clip(like((vn[a] + vn[b]) / 2, (v[a] + v[b]) / 2), 0, 1))) for a, b in ed]; p = shortest(nv, ed, cost, src, dst); seam.update((min(a, b), max(a, b)) for a, b in zip(p, p[1:])); return p
mid = np.abs(v[:, 0]) < 1e-6
for e, c in ef.items():                                    # line along belly, chest and throat; underside of the tail
    if mid[e[0]] and mid[e[1]] and len(c) == 2:
        n = (vn[e[0]] + vn[e[1]]) / 2; l = {lab[i] for i in c}
        if l == {TORSO} and n[2] < .35 or l == {HEAD} and n[2] < -.05 and v[e[0], 2] < .635 or l == {TAIL} and n[1] > .2: seam.add(e)
belly = {i for e in seam for i in e if mid[i]}
for s, sg in ((0, 1), (1, -1)):
    inner = lambda n, p, sg=sg: .5 - .5 * n[0] * sg
    for K in (FORE, HIND):
        ring = ends(K * 2 + s) - ends(SOLE * 2 + s); sole = {i for i in ends(SOLE * 2 + s) if (v[i, 1] > 0) == (K == FORE)}; p = path({K * 2 + s}, ring, sole, inner); path({TORSO * 2}, {p[0]}, belly, lambda n, p: 1.0)
    ring = ends(EAR * 2 + s); tip = {int(np.argmax(v[:, 2] * 10 + v[:, 0] * sg))}; path({EAR * 2 + s}, ring, tip, lambda n, p, sg=sg: .5 + .5 * (n[0] * sg * .83 - n[1] * .55))
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
for e in bm.edges: e.seam = tuple(sorted((e.verts[0].index, e.verts[1].index))) in seam
bm.to_mesh(me); bm.free(); hide = np.array([L.hidden(v[q]).all() for q in polys])
me.uv_layers.new(name="UVMap"); bu.active(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
try: bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', iterations=60, fill_holes=True, correct_aspect=True, margin=.002)
except TypeError: bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=.002)
bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
SC = {HEAD: 2.05, EAR: 1.25, TORSO: .92, FORE: 1.12, HIND: 1.0, TAIL: .72, SOLE: .75}
def get(): u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", u); return u.reshape(-1, 2)
ls = np.array([p.loop_start for p in me.polygons]); lt = np.array([p.loop_total for p in me.polygons]); u = get(); 
for K, k in SC.items(): idx = np.concatenate([np.arange(a, a + b) for a, b in zip(ls[lab == K], lt[lab == K])]); u[idx] *= k
# faces under the vest take no texture space
bm = bmesh.new(); bm.from_mesh(me); fl = bm.faces.layers.int.new("id"); [f_.__setitem__(fl, f_.index) for f_ in bm.faces]; lay = bm.loops.layers.uv["UVMap"]; k = 0
for f_ in bm.faces:
    for l in f_.loops: l[lay].uv = u[k]; k += 1
bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if hide[f_.index]], context='FACES_ONLY'); m2 = bpy.data.meshes.new("seen"); bm.to_mesh(m2); bm.free(); o2 = bpy.data.objects.new("seen", m2); bu.link(o2); bu.active(o2)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=.0022, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
uv = np.zeros((len(polys), 4, 2), np.float32); L2 = m2.uv_layers["UVMap"].data; ids = np.empty(len(m2.polygons), np.int32); m2.attributes["id"].data.foreach_get("value", ids)
for p, i in zip(m2.polygons, ids): c = [L2[j].uv[:] for j in p.loop_indices]; uv[i] = c + [c[-1]] * (4 - len(c))
f4 = np.array([q + [q[-1]] * (4 - len(q)) for q in polys]); np.savez(os.path.join(w_, "skin.npz"), v=v.astype(np.float32), f=f4, uv=uv, w=W.astype(np.float32), bones=np.array(names), label=lab, hide=hide, seam=np.array(sorted(seam)))
print("[skin] faces", len(polys), "hidden", int(hide.sum()), "per region", np.bincount(lab).tolist(), "max bones", int((W > 0).sum(1).max()))
