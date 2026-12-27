"""Shared by the vehicle models (helicopter, tank, sentry gun). Runs inside Blender. Built on art/creatures/hard.py: a Kit collects beveled solids that remember their paint zone,
hard.finish() unwraps them, vtex.py paints them. All coordinates X right, Y forward, Z up, meters."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
for p in (HERE, os.path.join(HERE, "..", "creatures"), os.path.join(HERE, "..", "lib")):
    if p not in sys.path: sys.path.insert(0, p)
from hard import *
bu.bx.DATA = os.environ.get("BF_DATA", bu.bx.DATA)      # another folder to export into while something is only being tried
A = np.array
X, Y, Z = A([1.0, 0, 0]), A([0, 1.0, 0]), A([0, 0, 1.0])


def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def flip(p): return A(p, float) * [-1, 1, 1]


class VKit(Kit):
    """Kit with the shapes vehicles need. bone: the mesh a part belongs to, s.bone unless given."""
    def __init__(s, zones, bone="body"): super().__init__(zones); s.bone = bone

    def beam(s, p, q, w, h, zone, up=(0, 0, 1), bevel=.004, side="c", bone=None, w2=None, h2=None, **k):
        """Rectangular bar from p to q: w across, h along up."""
        p, q = A(p, float), A(q, float); d = unit(q - p); u = A(up, float); u = unit(u - d * (u @ d)); r = np.cross(d, u); w2, h2 = w if w2 is None else w2, h if h2 is None else h2
        return s.loft([[p + r * a * w / 2 + u * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [q + r * a * w2 / 2 + u * b * h2 / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], zone, bone or s.bone, bevel, side, **k)

    def plate(s, corners, thick, zone, side="c", gap=.004, bevel=.006, out=None, bone=None, lift=0.0, taper=0.0, **k):
        """Sheet or armor plate on a planar polygon; the hidden underside is left out."""
        return s.slab(corners, thick, zone, bone or s.bone, inset=gap, bevel=bevel, lift=lift, side=side, taper=taper, out=out, **k)

    def board(s, corners, z0, z1, zone, side="c", out=None, bone=None, bevel=0.0, **k):
        """Closed board between two offsets of a planar polygon."""
        c = A(corners, float); m = c.mean(0); n = sum(np.cross(c[i] - m, c[(i + 1) % len(c)] - m) for i in range(len(c))); n = unit(n)
        if out is not None and (m - A(out, float)) @ n < 0: n = -n; c = c[::-1]
        k_ = len(c); v = np.vstack([c + n * z0, c + n * z1]); f = [list(range(k_))[::-1], list(range(k_, 2 * k_))] + [[i, (i + 1) % k_, k_ + (i + 1) % k_, k_ + i] for i in range(k_)]
        return s.solid(v, f, zone, bone or s.bone, bevel, side=side, **k)

    def ring(s, at, axis, r0, r1, w, zone, n=16, side="c", bone=None, **k):
        """Flat ring with a rectangular section: inner radius r0, outer r1, width w along the axis."""
        return s.lathe(at, axis, [(0, r0), (0, r1), (w, r1), (w, r0)], zone, bone or s.bone, n, side, closed=True, **k)

    def bolts(s, pts, nrm, r=.012, h=.008, zone="steel", side="c", bone=None, n=6):
        for p in pts: s.bolt(p, nrm, r, h, zone, bone or s.bone, side, n)

    def hose(s, pts, r, zone="hose", n=7, side="c", bone=None, k=3, **kw): return s.tube(spline(pts, k) if len(pts) > 2 else A(pts, float), r, zone, bone or s.bone, n, side, **kw)

    def moved(s, n0, shift):
        """Moves all parts added since n0."""
        for p in s.parts[n0:]: p["v"] = p["v"] + A(shift, float)


def foil(p0, c, th, up=Z, n=(0, .04, .16, .40, .75, 1.0)):
    """Airfoil section: leading edge p0, chord vector c, thickness ratio th, thickness direction up."""
    x = A(n); y = 5 * th * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x**2 + .2843 * x**3 - .1015 * x**4); p0, c, up = A(p0, float), A(c, float), A(up, float); L = np.linalg.norm(c)
    return [p0 + c * a + up * b * L for a, b in zip(x, y)] + [p0 + c * a - up * b * L for a, b in zip(x[-2:0:-1], y[-2:0:-1])]


def octo(y, w, z0, z1, c, x=0.0):
    """Eight-cornered section across Y: half width w, from z0 to z1, corners cut by c."""
    return [(x + a * (w if i else w - c), y, (z1 if b > 0 else z0) - (b * c if i else 0)) for a, b, i in ((-1, 1, 0), (1, 1, 0), (1, 1, 1), (1, -1, 1), (1, -1, 0), (-1, -1, 0), (-1, -1, 1), (-1, 1, 1))]
def arc(c, r, a0, a1, n, u, v): t = np.radians(np.linspace(a0, a1, n + 1)); c, u, v = A(c, float), A(u, float), A(v, float); return [c + u * r * np.cos(q) + v * r * np.sin(q) for q in t]


def only(src, bone, shift=(0, 0, 0)):
    """Copy of the object that keeps the faces of one bone."""
    c = src.copy(); c.data = src.data.copy(); bu.link(c); gi = src.vertex_groups[bone].index; keep = {v.index for v in c.data.vertices if any(g.group == gi and g.weight > .5 for g in v.groups)}; bu.active(c)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for p in c.data.polygons: p.select = not all(i in keep for i in p.vertices)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT'); c.data.transform(Matrix.Translation(shift)); c.vertex_groups.clear(); return c


def materials(c, zones, table, default):
    """Material slots by paint zone: table {zone: material}, everything else gets default."""
    z = np.empty(len(c.data.polygons), np.int32); c.data.attributes["zone"].data.foreach_get("value", z); names = [table.get(k, default) for k in zones]; use = sorted({names[i] for i in set(z.tolist())}); c.data.materials.clear()
    for n in use: c.data.materials.append(bu.flat_mat(n))
    c.data.polygons.foreach_set("material_index", np.array([use.index(names[i]) for i in z], np.int32))


# ------------------------------------------------------------------ export: levels of detail that first drop what is too small to see, vertex colors, wrecks
def fattr(me, k, t=np.int32): a = np.empty(len(me.polygons), t); me.attributes[k].data.foreach_get("value", a); return a
def vert_part(me):
    """Per vertex: number of its part, counted separately for the mirrored copies."""
    part = fattr(me, "part"); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); out = np.full(len(me.vertices), -1); out[vi] = np.repeat(part, lt); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); mir = fattr(me, "mir"); m = np.zeros(len(me.vertices), int); m[vi] = np.repeat(mir, lt); return np.where((m == 1) & (co[:, 0] < 0), out + 100000, out), co


def smart_lods(sizes):
    """Replaces the exporter's way to thin out: {ratio: smallest part in meters}. Parts below it go completely, the rest is collapsed until the ratio fits."""
    bx = bu.bx; orig = getattr(bx, "_plain_eval", None) or bx._eval_mesh; bx._plain_eval = orig
    def ev(ob, ratio, armature):
        if ratio > .999 or ratio not in sizes: return orig(ob, ratio, armature)
        c = ob.copy(); c.data = ob.data.copy(); bu.link(c); full = sum(len(p.vertices) - 2 for p in c.data.polygons); vp, co = vert_part(c.data); lo = {}; keep = np.ones(len(vp), bool)
        for i in np.unique(vp): m = vp == i; keep[m] = np.linalg.norm(co[m].max(0) - co[m].min(0)) >= sizes[ratio]
        bm = bmesh.new(); bm.from_mesh(c.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS'); bm.to_mesh(c.data); bm.free(); left = sum(len(p.vertices) - 2 for p in c.data.polygons); me = orig(c, min(1.0, ratio * full / max(1, left)), armature); bpy.data.objects.remove(c); return me
    bx._eval_mesh = ev


def vcolor(o, f):
    """Vertex color from f(points, zones per vertex) -> (ao, dirt, wet), each 0..1."""
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); z = np.zeros(len(co), int); z[vi] = np.repeat(fattr(me, "zone"), lt); c = np.ones((len(co), 4), np.float32); c[:, :3] = np.stack([np.broadcast_to(np.asarray(k, float), len(co)) for k in f(co, z)], 1); a = me.color_attributes.get("Col") or me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT'); a.data.foreach_set("color", c.ravel())


def vnoise(p, f, seed=0):
    """Smooth noise vectors, -1..1, for denting."""
    from mathutils import noise
    return A([noise.noise_vector(Vector(tuple(q * f + seed * 17.3))) for q in p])


class Wreck:
    """Moves the parts of a finished mesh about: every part is found by a rule on its center, size and zone."""
    def __init__(s, o, zones):
        s.o, s.me, s.zones = o, o.data, zones; s.vp, s.co = vert_part(s.me); s.ids = np.unique(s.vp); me = s.me; vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); vz = np.zeros(len(s.co), int); vz[vi] = np.repeat(fattr(me, "zone"), lt); s.vz = vz
        s.info = {i: (lambda m: dict(c=s.co[m].mean(0), lo=s.co[m].min(0), hi=s.co[m].max(0), z=zones[vz[m][0]], n=int(m.sum())))(s.vp == i) for i in s.ids}; s.gone = set()
    def find(s, rule): return [i for i, q in s.info.items() if i not in s.gone and rule(q)]
    def verts(s, ids): return np.isin(s.vp, ids)
    def drop(s, rule): s.gone |= set(s.find(rule))
    def turn(s, ids, pivot, axis, deg, move=(0, 0, 0)):
        m = s.verts(ids); p = A(pivot, float); s.co[m] = (s.co[m] - p) @ A(rotm(axis, deg)).T + p + A(move, float)
    def done(s):
        s.me.vertices.foreach_set("co", s.co.ravel()); s.me.update(); g = s.verts(list(s.gone)); bm = bmesh.new(); bm.from_mesh(s.me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if g[v.index]], context='VERTS'); bm.to_mesh(s.me); bm.free(); bu.active(s.o); m = s.o.modifiers.new("wn", 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 60; bu.apply_mods(s.o)


def place(o, m4):
    """Moves an object's mesh by a 4x4 matrix."""
    o.data.transform(Matrix([list(map(float, r)) for r in m4])); return o
def mat4(rot=None, move=(0, 0, 0)): m = np.eye(4); m[:3, :3] = np.eye(3) if rot is None else A(rot); m[:3, 3] = move; return m
def joined(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for x in objs: x.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); return objs[0]
def copy(o): c = o.copy(); c.data = o.data.copy(); bu.link(c); return c


# ------------------------------------------------------------------ the tank's running gear: where its wheels sit and how the track runs around them (the game draws it the same way, src/client/world_vehicles.cpp)
TRACK_X, TRACK_PITCH, TRACK_LINKS, LINK_T = 1.27, .172, 72, .042
WHEEL_Y, WHEEL_Z, WHEEL_R = (2.02, 1.21, .40, -.41, -1.22, -2.03), .382, .340
IDLER, SPROCKET = (2.665, .690, .300), (-2.665, .700, .300)          # y, z, radius of the inner face of the track
def track_path(n=720):
    """Closed curve of the track's inner face: arrays of points (y, z), arc length and total length. Down in front, back along the ground."""
    (iy, iz, ir), (sy, sz, sr) = IDLER, SPROCKET; gz = LINK_T; r = WHEEL_R; out = []
    def tangent(c0, r0, c1, r1, side):          # outer tangent of two circles, side +1 = left of the way from 0 to 1
        d = A(c1, float) - A(c0, float); L = np.linalg.norm(d); d /= L; m = A([-d[1], d[0]]) * side; c = (r0 - r1) / L; q = np.sqrt(max(0, 1 - c * c)); w = d * c + m * q; return A(c0) + w * r0, A(c1) + w * r1
    w0, w1 = (WHEEL_Y[0], WHEEL_Z), (WHEEL_Y[-1], WHEEL_Z); a0, a1 = tangent((iy, iz), ir, w0, r, 1); b0, b1 = tangent(w1, r, (sy, sz), sr, 1); top0, top1 = A([sy, sz + sr]), A([iy, iz + ir])
    def arc2(c, r_, p, q): c = A(c, float); t0, t1 = np.arctan2(*(A(p) - c)[::-1]), np.arctan2(*(A(q) - c)[::-1]); t1 = t1 - 2 * np.pi if t1 > t0 else t1; return [c + r_ * A([np.cos(t), np.sin(t)]) for t in np.linspace(t0, t1, 40)]
    out += arc2((iy, iz), ir, top1, a0) + arc2(w0, r, a1, (w0[0], w0[1] - r)) + arc2(w1, r, (w1[0], w1[1] - r), b0) + arc2((sy, sz), sr, b1, top0)
    ys = np.linspace(sy, iy, 60)[1:-1]; out += [A([y, top0[1] + (top1[1] - top0[1]) * (y - sy) / (iy - sy) - .040 * (np.sin(3 * np.pi * (y - sy) / (iy - sy))**2)]) for y in ys]
    P = A(out); P = np.vstack([P, P[:1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.linspace(0, s[-1], n + 1); return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1), t, s[-1]
def link_mats(offset=0.0, side=1):
    """Matrices of all links of one side."""
    P, t, L = track_path(); out = []
    for k in range(TRACK_LINKS):
        a = ((k + offset) / TRACK_LINKS % 1) * L; h = .5 * L / TRACK_LINKS; f = lambda x: A([np.interp(x % L, t, P[:, 0]), np.interp(x % L, t, P[:, 1])]); p, q = f(a - h), f(a + h); c = (p + q) / 2; d = unit(q - p); y = A([0, d[0], d[1]]); z = A([0, -d[1], d[0]])      # forward along the track, up = inwards
        x = np.cross(y, z); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, (TRACK_X * side, c[0], c[1]); out.append(m)
    return out


def save_show(o, path, zones):
    """Any finished object for look.py."""
    me = o.data; me.calc_loop_triangles(); lt = A([t.loops[:] for t in me.loop_triangles]).ravel(); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv); nr = np.empty(len(me.loops) * 3, np.float32); me.loops.foreach_get("normal", nr); pi = A([t.polygon_index for t in me.loop_triangles]); co = bu.verts(o)
    np.savez_compressed(path, v=co, t=vi[lt].reshape(-1, 3), n=nr.reshape(-1, 3)[lt].reshape(-1, 3, 3), uv=uv.reshape(-1, 2)[lt].reshape(-1, 3, 2), zone=fattr(me, "zone")[pi], zones=np.array(zones), bones=np.array(["body"]), vb=np.zeros(len(co), int)); print("[show]", path, len(pi), "tris", co.min(0).round(2), co.max(0).round(2))
