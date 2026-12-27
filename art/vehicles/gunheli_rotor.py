"""Exports the main rotor after it broke off in the crash: data/mesh/veh_gunheli_rotor.bfm.
  tools/room.sh 3 blender -b --factory-startup -P art/vehicles/gunheli_rotor.py
Read back from data/mesh/heli_rotor.bfm (same texture space, nothing extra on the card), without the soft see-through disc that stands for fast blades: on the ground that disc looked like a sheet of glass.
Blade 0 (+X) has a kink, blade 1 (+Y) hangs down to the ground, 2 (-X) and 3 (-Y) are torn off: the game turns this short side to the wreck. The hub rests .24 m above the ground."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vkit import *
import bf_read
bx = bu.bx; R = np.radians; m = bf_read.read_bfm("heli_rotor"); use = [i for i, n in enumerate(m["mats"]) if n != "rotor_blur"]; T = m["t"][np.isin(m["m"], use)]; assert use and len(T)
bu.clear() if hasattr(bu, "clear") else bpy.ops.wm.read_factory_settings(use_empty=True)

# ---- parts that hang together: the four blades are the long ones
_, w = np.unique(np.round(m["v"] / 2e-4).astype(np.int64), axis=0, return_inverse=True); w = w.reshape(-1); root = np.arange(w.max() + 1)
def top(i):
    while root[i] != i: root[i] = root[root[i]]; i = root[i]
    return i
for a, b, c in w[T]: ra, rb, rc = top(a), top(b), top(c); root[rb] = ra; root[top(rc)] = ra
group = np.array([top(w[t[0]]) for t in T]); far = np.hypot(m["v"][:, 0], m["v"][:, 1]); blades = {}
for g in np.unique(group):
    v = np.unique(T[group == g])
    if far[v].max() > 5: c = m["v"][v][:, :2].mean(0); blades[int(round(np.degrees(np.arctan2(c[1], c[0])) / 90)) % 4] = g
assert sorted(blades) == [0, 1, 2, 3], blades


def part(tris, name):
    bm = bmesh.new(); at = {i: bm.verts.new(m["v"][i]) for i in np.unique(tris)}; uv = bm.loops.layers.uv.new("UVMap")
    for t in tris:
        try: f = bm.faces.new([at[i] for i in t])
        except ValueError: continue
        for l, i in zip(f.loops, t): l[uv].uv = (m["uv"][i][0], 1 - m["uv"][i][1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4); return bm


def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
S = np.linspace(0, 6.6, 1321); step = S[1] - S[0]
def bent(P, k, up, side, twist):
    """Moves the points of blade k along a new center line. up, side, twist: angles (radians) as functions of the distance from the hub."""
    a = k * np.pi / 2; u, v = A([np.cos(a), np.sin(a), 0]), A([-np.sin(a), np.cos(a), 0]); th, ps, tw = up(S), side(S), twist(S); d = np.stack([np.cos(th) * np.cos(ps), np.cos(th) * np.sin(ps), np.sin(th)], 1); line = np.vstack([[0, 0, 0], np.cumsum((d[1:] + d[:-1]) / 2 * step, 0)])
    s = P @ u; q = lambda f: np.interp(s, S, f); c = np.stack([q(line[:, i]) for i in range(3)], 1); t = np.stack([q(d[:, i]) for i in range(3)], 1); t /= np.linalg.norm(t, axis=1, keepdims=True); e = np.cross([0, 0, 1.0], t); e /= np.linalg.norm(e, axis=1, keepdims=True); n = np.cross(t, e); r = q(tw)[:, None]
    e, n = e * np.cos(r) + n * np.sin(r), n * np.cos(r) - e * np.sin(r); L = c + e * (P @ v)[:, None] + n * P[:, 2:3]; return L[:, :1] * u + L[:, 1:2] * v + L[:, 2:3] * Z


ramp = lambda a, b, h: (lambda s: h * smooth01((s - a) / (b - a))); add = lambda *f: (lambda s: sum(g(s) for g in f)); none = lambda s: s * 0
FALL = {0: (6.6, add(ramp(1.1, 2.6, -.065), ramp(3.55, 3.95, .36), ramp(4.6, 6.4, -.16)), ramp(3.5, 4.0, .16), ramp(3.4, 4.2, -.34)),
        1: (6.6, add(ramp(1.0, 2.2, -.085), ramp(3.4, 5.2, .080)), ramp(2.6, 6.2, -.42), ramp(2.0, 6.0, .16)),
        2: (3.12, add(ramp(1.1, 2.0, -.05), ramp(2.1, 3.1, .62)), ramp(1.6, 3.0, .14), ramp(1.6, 3.1, .42)),
        3: (1.86, add(ramp(1.15, 1.5, -.12)), ramp(1.15, 1.75, -.52), ramp(1.2, 1.8, -.30))}
steel = next(t for g in np.unique(group) if g not in blades.values() for t in T[group == g] if far[t].min() > .60 and far[t].max() < 1.2); SUV = m["uv"][steel].mean(0)
out = []; rng = np.random.default_rng(7)
for k, (cut, up, side, twist) in FALL.items():
    bm = part(T[group == blades[k]], f"blade{k}"); a = k * np.pi / 2; u = Vector((np.cos(a), np.sin(a), 0)); uv = bm.loops.layers.uv.active
    for r in np.arange(1.25, min(cut, 6.2), .30): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=u * r, plane_no=u, dist=1e-4)
    if cut < 6.5:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=u * cut, plane_no=u, dist=1e-4, clear_outer=True); rim = [e for e in bm.edges if len(e.link_faces) == 1 and all(abs(q.co.dot(u) - cut) < 2e-3 for q in e.verts)]; new = bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]
        for f in new:
            for l in f.loops: l[uv].uv = tuple(SUV * [1, -1] + [0, 1])
        bmesh.ops.triangulate(bm, faces=new)
        # torn, not cut: every point of the rim ends somewhere else, the skins of the two sides do not meet
        for q in {q for e in bm.edges if e.is_valid for q in e.verts if abs(q.co.dot(u) - cut) < 2e-3}: j = rng.uniform(-.17, .05) + .05 * np.sin(17 * (q.co.x + q.co.y)); q.co += u * j; q.co.z += rng.uniform(-.018, .018)
        # the spar still sticks out of it
        c0, w_, h_, L = cut - .12, .030, .012, .30 if k == 2 else .19; v = Vector((-np.sin(a), np.cos(a), 0)); z = np.mean([q.co.z for q in bm.verts if abs(q.co.dot(u) - cut) < .25]); P = [u * (c0 + L * i + (.03 * x if i else 0)) + v * (x * w_ + .02) + Vector((0, 0, z + y * h_)) for i in (0, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; V_ = [bm.verts.new(p) for p in P]
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            f = bm.faces.new([V_[i] for i in f])
            for l in f.loops: l[uv].uv = tuple(SUV * [1, -1] + [0, 1])
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(f"blade{k}"); bm.to_mesh(me); bm.free(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = bent(co.reshape(-1, 3), k, up, side, twist); co[:, 2] = np.maximum(co[:, 2], -.235); me.vertices.foreach_set("co", co.astype(np.float32).ravel()); me.update(); o = bpy.data.objects.new(f"blade{k}", me); bu.link(o); out.append(o); print(f"[rotor] blade {k}: reach {np.hypot(co[:, 0], co[:, 1]).max():.2f} m, height {co[:, 2].min():.2f} to {co[:, 2].max():.2f} m")
bm = part(T[~np.isin(group, list(blades.values()))], "hub"); me = bpy.data.meshes.new("hub"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("hub", me); bu.link(o); out.append(o)
o = joined(out); me = o.data; me.materials.clear(); me.materials.append(bu.flat_mat("heli")); me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32)); me.shade_smooth(); me.set_sharp_from_angle(angle=R(42)); w = o.modifiers.new("wn", 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60; bu.apply_mods(o)
co = bu.verts(o).astype(float); r = np.hypot(co[:, 0], co[:, 1]); n = vnoise(co, 1.7, 3)[:, 0]; c = me.color_attributes.get("Col") or me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT'); q = np.ones((len(co), 4), np.float32); q[:, 0] = .92; q[:, 1] = np.clip(.42 + .4 * n + .3 * (r < 1.2), 0, 1); q[:, 2] = .85; c.data.foreach_set("color", q.ravel())
print("[rotor] bounds", co.min(0).round(2), co.max(0).round(2)); bx.export_mesh(o, "veh_gunheli_rotor", lods=[(1.0, 24), (.42, 1e9)])
