"""Hard-surface kit for the machines (runs inside Blender, no GPU). A Kit collects small beveled solids; every face remembers its zone (paint, frame, steel, rubber ...)
and every vertex its bone weights. finish() joins them, unwraps, mirrors the right side to the left with shared texture space, and saves an .npz that texkit.py paints on.
All coordinates are model space in the rest pose: X right, Y forward, Z up."""
import math, os, sys
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_util as bu


def rotm(axis, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 3, axis))


def spline(pts, n=8, closed=False):
    """Catmull-Rom through the points."""
    p = np.asarray(pts, float); q = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(len(q) - 3):
        a, b, c, d = q[i:i + 4]
        for k in range(n): t = k / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    if not closed: out.append(p[-1])
    return np.array(out)


class Kit:
    def __init__(s, zones): s.zones = zones; s.parts = []      # parts: dict(v, f, zone, w, side)

    # ---------------------------------------------------------------- basic solids
    def solid(s, v, f, zone, bone, bevel=.0025, segs=1, side="c", sharp=28, group=None, smooth=None, open=(), plain=()):
        """Closed polyhedron -> beveled part. side: c = as is, r = right side, also mirrored to the left. open: indices of faces nobody can see; they are left out. plain: faces whose edges stay unbeveled."""
        bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, p))) for p in v]; hid, pln = [], set()
        for i, q in enumerate(f):
            try: g = bm.faces.new([vs[i] for i in q]); hid += [g] if i in open else []; pln |= {g} if i in plain else set()
            except ValueError: pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if hid: bmesh.ops.delete(bm, geom=hid, context='FACES_ONLY')
        if bevel > 0:
            ed = [e for e in bm.edges if len(e.link_faces) == 2 and math.degrees(e.calc_face_angle(0)) > sharp and not any(q in pln for q in e.link_faces)]
            if ed: bmesh.ops.bevel(bm, geom=ed, offset=bevel, offset_type='OFFSET', segments=segs, profile=.6, affect='EDGES', clamp_overlap=True)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.verts.ensure_lookup_table(); bm.verts.index_update()
        V = np.array([x.co[:] for x in bm.verts]); F = [[x.index for x in q.verts] for q in bm.faces]; bm.free()
        s.parts.append(dict(v=V, f=F, zone=zone, w=bone, side=side, smooth=smooth, group=group)); return s.parts[-1]

    def prism(s, prof, x0, x1, zone, bone, bevel=.003, taper=None, side="c", axis="x", segs=1, **k):
        """Side-view polygon [(y, z)] extruded across X from x0 to x1. taper = (scale, dy, dz) of the outer end. axis z: polygon is (x, y), extruded up; axis y: (x, z) along Y."""
        p = np.asarray(prof, float); n = len(p); c = p.mean(0); q = p.copy()
        if taper is not None: sc, dy, dz = taper; q = c + (p - c) * sc + np.array([dy, dz])
        mk = {"x": lambda a, u: np.column_stack([np.full(n, u), a[:, 0], a[:, 1]]), "y": lambda a, u: np.column_stack([a[:, 0], np.full(n, u), a[:, 1]]), "z": lambda a, u: np.column_stack([a[:, 0], a[:, 1], np.full(n, u)])}[axis]
        v = np.vstack([mk(p, x0), mk(q, x1)]); f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        return s.solid(v, f, zone, bone, bevel, segs, side, **k)

    def box(s, c, size, zone, bone, bevel=.003, rot=None, side="c", **k):
        h = np.array(size) / 2; v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h; v = v @ np.array(rot).T if rot is not None else v
        return s.solid(v + np.array(c), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], zone, bone, bevel, side=side, **k)

    def loft(s, secs, zone, bone, bevel=.003, side="c", caps=True, segs=1, **k):
        """secs: list of closed 3D polygons with the same number of points."""
        n = len(secs[0]); v = np.vstack(secs); f = []
        for i in range(len(secs) - 1): f += [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for j in range(n)]
        if caps: f += [list(range(n))[::-1], list(range((len(secs) - 1) * n, len(secs) * n))]
        return s.solid(v, f, zone, bone, bevel, segs, side, **k)

    def slab(s, corners, thick, zone, bone, inset=0.0, bevel=.0025, lift=0.0, side="c", taper=0.0, out=None, **k):
        """Armor plate: planar polygon in space, inset, then extruded along its normal. out: a point the normal should point away from."""
        c = np.asarray(corners, float); m = c.mean(0); nrm = np.zeros(3)
        for i in range(len(c)): nrm += np.cross(c[i] - m, c[(i + 1) % len(c)] - m)
        nrm /= np.linalg.norm(nrm)
        if out is not None and (m - np.asarray(out)) @ nrm < 0: nrm = -nrm; c = c[::-1]
        c = _inset(c, nrm, inset) + nrm * lift; top = _inset(c, nrm, taper) + nrm * thick; n = len(c); v = np.vstack([c, top])
        f = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        return s.solid(v, f, zone, bone, bevel, side=side, open=(0,), **k)

    def cyl(s, a, b, r, zone, bone, n=14, bevel=.002, r2=None, side="c", hollow=None, segs=1, **k):
        """Cylinder or cone from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, (0, 0, 1.0) if abs(d[2]) < .9 else (1.0, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); t = np.arange(n) * 2 * np.pi / n + np.pi / n; ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w; r2 = r if r2 is None else r2
        v = np.vstack([a + ring * r, b + ring * r2]); f = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        return s.solid(v, f, zone, bone, bevel, segs, side, sharp=max(28, 360 / n + 8), **k)

    def lathe(s, a, d, prof, zone, bone, n=16, side="c", closed=False, bevel=0, **k):
        """Turned part: prof [(distance along d, radius)], axis through a along d. First/last radius 0 closes it."""
        a, d = np.asarray(a, float), np.asarray(d, float); d = d / np.linalg.norm(d); u = np.cross(d, (0, 0, 1.0) if abs(d[2]) < .9 else (1.0, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); t = np.arange(n) * 2 * np.pi / n + np.pi / n; ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w; v, rows = [], []
        for h, r in prof:
            if r < 1e-6: rows.append([len(v)] * n); v.append(a + d * h)
            else: rows.append(list(range(len(v), len(v) + n))); v += list(a + d * h + ring * r)
        f = []
        for p, q in list(zip(rows[:-1], rows[1:])) + ([(rows[-1], rows[0])] if closed else []):
            for i in range(n):
                j = (i + 1) % n; g = [p[i], p[j], q[j], q[i]]; g = [x for m, x in enumerate(g) if x not in g[:m]]
                if len(g) > 2: f.append(g)
        return s.solid(np.array(v), f, zone, bone, bevel, side=side, sharp=360, **k)

    def tube(s, pts, r, zone, bone, n=8, side="c", weights=None, caps=True, ribs=None, **k):
        """Hose along a polyline. bone may be a function(point index / count) -> {bone: weight}. ribs = (spacing, extra radius) makes a corrugated hose."""
        p = np.asarray(pts, float); m = len(p); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); u = np.cross(d[0], (0, 0, 1.0) if abs(d[0][2]) < .9 else (1.0, 0, 0)); u /= np.linalg.norm(u); v, f = [], []; t = np.arange(n) * 2 * np.pi / n; rr = np.full(m, r) if np.isscalar(r) else np.asarray(r, float)
        for i in range(m): u = u - d[i] * (u @ d[i]); u /= np.linalg.norm(u); w = np.cross(d[i], u); v += list(p[i] + rr[i] * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w))
        for i in range(m - 1): f += [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for j in range(n)]
        if caps: f += [list(range(n))[::-1], list(range((m - 1) * n, m * n))]
        w = [bone(i / (m - 1)) for i in range(m) for _ in range(n)] if callable(bone) else bone; part = s.solid(np.array(v), f, zone, "?", 0, side=side, smooth=True, **k)
        if callable(bone): part["w"] = [bone(np.clip(_nearest(p, x), 0, 1)) for x in part["v"]]
        else: part["w"] = bone
        return part

    def bolt(s, at, nrm, r=.005, h=.003, zone="steel", bone="body", side="c", n=6):
        at, nrm = np.asarray(at, float), np.asarray(nrm, float); nrm = nrm / np.linalg.norm(nrm); return s.cyl(at - nrm * .001, at + nrm * h, r, zone, bone, n=n, bevel=0, r2=r * .86, side=side, open=(0,))

    # ---------------------------------------------------------------- output
    def tri_count(s): return sum((2 if p["side"] == "r" else 1) * sum(len(q) - 2 for q in p["f"]) for p in s.parts)

    def finish(s, name, bones, angle=66, margin=.0013, mirror_bone=None, uv_scale=None, keep_sharp=50):
        """Joins, unwraps center and right parts, adds mirrored left copies on the same texture space. Returns the Blender object (material slot 0 only)."""
        V, F, Z, W, base, smooth, pid = [], [], [], [], 0, [], []
        for i, p in enumerate(s.parts): V.append(p["v"]); F += [[k + base for k in q] for q in p["f"]]; Z += [s.zones.index(p["zone"])] * len(p["f"]); W += list(p["w"]) if isinstance(p["w"], list) else [p["w"]] * len(p["v"]); base += len(p["v"]); pid += [i] * len(p["f"]); smooth += [bool(p["smooth"])] * len(p["f"])
        o = bu.mesh(name, np.vstack(V), F); me = o.data; assert len(me.polygons) == len(F), (len(me.polygons), len(F))
        a = me.attributes.new("zone", 'INT', 'FACE'); a.data.foreach_set("value", np.array(Z, np.int32)); a = me.attributes.new("part", 'INT', 'FACE'); a.data.foreach_set("value", np.array(pid, np.int32)); side = np.array([s.parts[i]["side"] == "r" for i in pid], np.int32); a = me.attributes.new("mir", 'INT', 'FACE'); a.data.foreach_set("value", side)
        for b in bones: o.vertex_groups.new(name=b)
        gi = {b: o.vertex_groups[b] for b in bones}; by = {}
        for i, w in enumerate(W):
            for b, x in (w.items() if isinstance(w, dict) else [(w, 1.0)]): by.setdefault((b, round(float(x), 4)), []).append(i)
        for (b, x), ix in by.items():
            if x > 0: gi[b].add(ix, x, 'REPLACE')
        # texture space: one chart set for center + right, then mirror
        me.uv_layers.new(name="UVMap"); bu.active(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=.3, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode='OBJECT')
        if uv_scale: s._scale_zones(o, uv_scale)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=margin, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
        # soft plates, crisp corners
        for e in me.edges: e.use_edge_sharp = False
        bm = bmesh.new(); bm.from_mesh(me)
        for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and math.degrees(e.calc_face_angle(0)) > keep_sharp)
        bm.to_mesh(me); bm.free(); m = o.modifiers.new("wn", 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 60; m.mode = 'FACE_AREA'; bu.apply_mods(o)
        if side.any(): o = s._mirror(o, mirror_bone or (lambda b: b[:-1] + "l" if b.endswith("r") else b))
        return o

    def _scale_zones(s, o, scales):
        """More or fewer texels for some zones: {zone: factor}."""
        me = o.data; uv = np.empty(len(me.loops) * 2, np.float32); lay = me.uv_layers["UVMap"].data; lay.foreach_get("uv", uv); uv = uv.reshape(-1, 2); z = np.empty(len(me.polygons), np.int32); me.attributes["zone"].data.foreach_get("value", z); ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", ls); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt)
        for k, sc in scales.items(): m = np.isin(z, [s.zones.index(k)]); idx = np.concatenate([np.arange(a, a + b) for a, b in zip(ls[m], lt[m])]) if m.any() else []; uv[idx] *= sc
        lay.foreach_set("uv", uv.ravel())

    def _mirror(s, o, mb):
        c = o.copy(); c.data = o.data.copy(); bu.link(c); bm = bmesh.new(); bm.from_mesh(c.data); lay = bm.faces.layers.int["mir"]; bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] == 0], context='FACES'); bm.to_mesh(c.data); bm.free()
        nrm = np.empty(len(c.data.loops) * 3, np.float32); c.data.loops.foreach_get("normal", nrm); nrm = nrm.reshape(-1, 3)
        c.data.transform(Matrix.Diagonal((-1, 1, 1, 1))); c.data.flip_normals()
        ren = {g.name: mb(g.name) for g in c.vertex_groups if mb(g.name) != g.name}                       # right -> left; the copy's own (empty) left groups make room first
        for g in [g for g in c.vertex_groups if g.name in set(ren.values())]: c.vertex_groups.remove(g)
        for a, b in ren.items(): c.vertex_groups[a].name = b
        bu.active(c); m = c.modifiers.new("wn", 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 60; bu.apply_mods(c)
        bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); extra = [g.name for g in o.vertex_groups if "." in g.name]; assert not extra, extra; return o


def _nearest(p, x):
    d = np.linalg.norm(p - x, axis=1); return float(np.argmin(d)) / (len(p) - 1)


def _inset(c, n, d):
    """Moves every edge of a planar polygon inwards by d."""
    if abs(d) < 1e-9: return c.copy()
    k = len(c); out = []
    for i in range(k):
        a, b, e = c[i - 1], c[i], c[(i + 1) % k]; u = b - a; u /= np.linalg.norm(u); w = e - b; w /= np.linalg.norm(w); nu, nw = np.cross(n, u), np.cross(n, w); q = nu + nw; q /= max(q @ nu, .25); out.append(b + q * d)
    return np.array(out)


def save_npz(o, path, zones):
    """Geometry for texkit: corner tables (positions, normals, uvs), zone, side and part per triangle."""
    me = o.data; me.calc_loop_triangles(); nt = len(me.loop_triangles); lt = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", lt); pi = np.empty(nt, np.int32); me.loop_triangles.foreach_get("polygon_index", pi); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); nr = np.empty(len(me.loops) * 3, np.float32); me.loops.foreach_get("normal", nr); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv); at = {}
    for k in ("zone", "part", "mir"): a = np.empty(len(me.polygons), np.int32); me.attributes[k].data.foreach_get("value", a); at[k] = a[pi]
    v = bu.verts(o); gn = [g.name for g in o.vertex_groups]; dom = np.array([max(((e.weight, e.group) for e in x.groups), default=(0, 0))[1] for x in me.vertices], np.int32)
    np.savez_compressed(path, v=v, t=vi[lt].reshape(-1, 3), n=nr.reshape(-1, 3)[lt].reshape(-1, 3, 3), uv=uv.reshape(-1, 2)[lt].reshape(-1, 3, 2), zone=at["zone"], part=at["part"], mir=at["mir"], zones=np.array(zones), bones=np.array(gn), vb=dom); print("[hard] saved", path, nt, "tris")
