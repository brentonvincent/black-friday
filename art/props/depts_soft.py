"""Soft things for the department props: rounded upholstery, and cloth that really was simulated (cushions, pillows, duvets, hanging clothes, tarps).
Simulations are deterministic; their results are kept in depts_src/cloth so that a rebuild is quick. DEPTS_CACHE=0 forces a new run."""
import hashlib, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_kit import *
CACHE = os.environ.get("DEPTS_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "depts_src", "cloth"))

def ticks(h, r, n):
    """Grid lines across one axis: dense in the rounded edge, n in the flat middle."""
    a = [-h, -h + r * .30, -h + r] if r > 1e-6 else [-h]; m = [-h + r + (2 * h - 2 * r) * i / n for i in range(1, n)]; return a + m + [-x for x in a[::-1]]
def softbox(mb, c, d, r, mat, puff=0.0, n=(6, 6, 4), pipe=None, faces="xXyYzZ", k=None, wob=0.0, sag=0.0, seed=0, smooth=80):
    """Upholstered block: rounded edges, bulging faces. c = center, d = full size, puff = bulge of the face middles in meters (number or per axis)."""
    if mb.lod == 1: n = tuple(max(1, q // 2) for q in n)
    if mb.lod == 2: n = (1, 1, 1)
    H = [x / 2 for x in d]; r = min(r, min(H) * .98); pf = puff if isinstance(puff, (tuple, list)) else (puff,) * 3; k = k or per_m(mat); V, ix, F, U = [], {}, [], []; du, dv = mb._off(mat); T = [ticks(H[i], r if mb.lod < 2 else r * .5, n[i]) if mb.lod < 2 else [-H[i], -H[i] + r * .5, H[i] - r * .5, H[i]] for i in range(3)]
    def pos(p, a, sg):
        q = [max(-H[i] + r, min(H[i] - r, p[i])) for i in range(3)]; v = Vector([p[i] - q[i] for i in range(3)]); L = v.length; o = Vector(q) + (v / L * r if L > 1e-9 else Vector())
        for i in range(3):
            if pf[i]:
                b, e = [j for j in range(3) if j != i]; f = (1 - (p[b] / H[b]) ** 4) * (1 - (p[e] / H[e]) ** 4); o[i] += (1 if p[i] > 0 else -1) * (abs(p[i]) / H[i]) ** 6 * pf[i] * max(f, 0)
        if wob: o += Vector([math.sin(o.x * 23 + seed + i * 2.1) * math.sin(o.y * 19 + seed * 1.7 + i) * math.cos(o.z * 21 + seed * .6) for i in range(3)]) * wob
        if sag: o.z -= sag * (1 - (p[0] / H[0]) ** 2) * (1 - (p[1] / H[1]) ** 2) * (p[2] > 0)
        return o
    for f in faces:
        a, sg = AXES[f]; b, e = [i for i in range(3) if i != a]; ids = {}
        for i, s_ in enumerate(T[b]):
            for j, t_ in enumerate(T[e]):
                p = [0, 0, 0]; p[a] = sg * H[a]; p[b] = s_; p[e] = t_; o = pos(p, a, sg); key = tuple(round(x, 5) for x in o)
                if key not in ix: ix[key] = len(V); V.append((c[0] + o.x, c[1] + o.y, c[2] + o.z))
                ids[i, j] = (ix[key], tuple(q * k for q in _fuv(a, sg, p)))
        for i in range(len(T[b]) - 1):
            for j in range(len(T[e]) - 1):
                q = [ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1]]; v = [Vector(V[t[0]]) for t in q]; nn = (v[2] - v[0]).cross(v[3] - v[1])
                if nn[a] * sg < 0: q = q[::-1]
                w = []
                for t in q:
                    if not w or t[0] != w[-1][0]: w.append(t)
                if len(w) > 2 and w[0][0] == w[-1][0]: w.pop()
                if len(w) > 2: F.append(tuple(t[0] for t in w)); U.append([(t[1][0] + du, t[1][1] + dv) for t in w])
    mb.add(V, F, U, mat, smooth)
    if pipe and mb.lod == 0:
        for z in (-1, 1):
            h = H[2] - r * .42; x, y = H[0] - r * .28, H[1] - r * .28; P = bend([(x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, 0), (x, -y, 0)], r * .9, 3); mb.tube([(c[0] + p[0], c[1] + p[1], c[2] + z * h) for p in P], pipe, mat, 5)
def _fuv(a, sg, p): return (p[1] * sg, p[2]) if a == 0 else (-p[0] * sg, p[2]) if a == 1 else (-p[0], -p[1] * sg)

# ------------------------------------------------------------------------------------------------ cloth simulation
def new_ob(name, V, F, UV=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    if UV:
        l = me.uv_layers.new(name="UVMap"); i = 0
        for f in UV:
            for t in f: l.data[i].uv = t; i += 1
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def collider(V, F, thick=.004, fric=30):
    o = new_ob("col", V, F); m = o.modifiers.new("c", 'COLLISION'); o.collision.thickness_outer = thick; o.collision.thickness_inner = .02; o.collision.cloth_friction = fric; o.collision.damping = .6; return o
def box_col(x0, x1, y0, y1, z0, z1, **kw): V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; return collider(V, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], **kw)
def simulate(key, ob, cols=(), frames=45, pressure=0.0, pin=None, mass=.25, tension=20, bend_=.4, quality=7, shrink=0.0, gravity=1.0, damp=2.0, self_=False, dist=.004, move=None, air=1.0):
    """Runs cloth on ob and bakes the last frame into its mesh. pin = {vertex index: weight}. move(frame) may animate colliders."""
    os.makedirs(CACHE, exist_ok=True) if CACHE != "0" else None; h = hashlib.md5(repr((key, [tuple(round(x, 4) for x in v.co) for v in ob.data.vertices][::7], frames, pressure, mass, tension, bend_, quality, shrink, gravity, damp, self_, dist, sorted((pin or {}).items())[:40], [tuple(round(x, 4) for v in c.data.vertices for x in v.co)[:60] for c in cols])).encode()).hexdigest()[:16]; path = os.path.join(CACHE, f"{key}_{h}.npy")
    if CACHE != "0" and os.path.exists(path): co = np.load(path)
    else:
        sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; sc.gravity = (0, 0, -9.81 * gravity); sc.frame_set(1)
        if pin:
            g = ob.vertex_groups.new(name="pin")
            for i, w in pin.items(): g.add([i], w, 'REPLACE')
        m = ob.modifiers.new("cloth", 'CLOTH'); s = m.settings; s.quality = quality; s.mass = mass; s.tension_stiffness = s.compression_stiffness = tension; s.shear_stiffness = tension * .5; s.bending_stiffness = bend_; s.tension_damping = s.compression_damping = damp * 3; s.shear_damping = damp * 2; s.bending_damping = .5; s.air_damping = air; s.shrink_min = shrink
        if pin: s.vertex_group_mass = "pin"
        if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
        c = m.collision_settings; c.use_collision = bool(cols); c.distance_min = dist; c.collision_quality = 3; c.use_self_collision = self_; c.self_distance_min = dist * 1.2; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
        for f in range(1, frames + 1):
            if move: move(f)
            sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg).to_mesh(); co = np.empty(len(ev.vertices) * 3, np.float32); ev.vertices.foreach_get("co", co); ob.evaluated_get(dg).to_mesh_clear(); ob.modifiers.remove(m); sc.frame_set(1)
        if CACHE != "0": np.save(path, co)
    ob.data.vertices.foreach_set("co", co); ob.data.update()
    for c in cols: me = c.data; bpy.data.objects.remove(c); bpy.data.meshes.remove(me)
    for p in ob.data.polygons: p.use_smooth = True
    return ob
def pillow(key, w, h, n=22, pressure=2.4, k=2.0, shrink=-.02, flat=.0, seam=.004, **kw):
    """Two sewn panels blown up: a throw pillow standing in the XZ plane, facing +Y, centered on the origin."""
    m = max(6, int(round(n * h / w))); V, ix, F, U = [], {}, [], []
    for sd in (1, -1):
        for j in range(m + 1):
            for i in range(n + 1):
                edge = i in (0, n) or j in (0, m); key_ = (i, j) if edge else (i, j, sd)
                if key_ not in ix: ix[key_] = len(V); u, v = i / n * 2 - 1, j / m * 2 - 1; pin_ = 1 - .055 * (u * u * (1 - v * v) + 0) ; V.append((-u * w / 2 * (1 - .05 * (1 - v * v)), 0 if edge else sd * .012, v * h / 2 * (1 - .05 * (1 - u * u))))
        for j in range(m):
            for i in range(n):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; f = [ix[a] if a in ix else ix[(*a, sd)] for a in q]; uv = [((a[0] / n - .5) * w * k * sd + .3 * sd, (a[1] / m - .5) * h * k) for a in q]
                if sd < 0: f = f[::-1]; uv = uv[::-1]
                F.append(f); U.append(uv)
    o = new_ob("pillow", V, F, U); return simulate(key, o, pressure=pressure, shrink=shrink, gravity=0, frames=kw.pop("frames", 40), **kw)
def cushion(key, w, d, h, n=16, pressure=1.6, k=2.0, corner=.02, **kw):
    """Boxed seat cushion, center at the origin, inflated so the top crowns and the edges pull in."""
    nx, ny, nz = n, max(6, int(round(n * d / w))), 4; mb = MB(0, 1); tick = lambda H, c: [-H + 2 * H * i / c for i in range(c + 1)]; V, ix, F, U = [], {}, [], []; H = (w / 2, d / 2, h / 2); T = (tick(H[0], nx), tick(H[1], ny), tick(H[2], nz))
    for a, sg in AXES.values():
        b, e = [i for i in range(3) if i != a]
        for i in range(len(T[b]) - 1):
            for j in range(len(T[e]) - 1):
                q = []
                for s_, t_ in ((T[b][i], T[e][j]), (T[b][i + 1], T[e][j]), (T[b][i + 1], T[e][j + 1]), (T[b][i], T[e][j + 1])): p = [0, 0, 0]; p[a] = sg * H[a]; p[b] = s_; p[e] = t_; q.append(tuple(p))
                n_ = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[0]))
                if n_[a] * sg < 0: q = q[::-1]
                f = []
                for p in q:
                    key_ = tuple(round(x, 5) for x in p)
                    if key_ not in ix:
                        ix[key_] = len(V); v = list(p); ex = sum(abs(abs(p[i]) - H[i]) < 1e-6 for i in range(3)); L = (1 - corner / max(w, d) * (ex - 1)) if ex > 1 else 1; V.append(tuple(x * L for x in v))
                    f.append(ix[key_])
                F.append(f); U.append([tuple(t * k for t in _fuv(a, sg, p)) for p in q])
    o = new_ob("cushion", V, F, U); return simulate(key, o, pressure=pressure, gravity=0, frames=kw.pop("frames", 32), **kw)
def drape(key, x0, x1, y0, y1, z, nx, ny, cols, k=2.0, fn=None, frames=70, **kw):
    """Flat sheet falling over colliders."""
    V = [((x0 + (x1 - x0) * i / nx), (y0 + (y1 - y0) * j / ny), z) for j in range(ny + 1) for i in range(nx + 1)]; V = [fn(v) for v in V] if fn else V; F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    U = [[(-(x0 + (x1 - x0) * (q % (nx + 1)) / nx) * k, (y0 + (y1 - y0) * (q // (nx + 1)) / ny) * k) for q in f] for f in F]; return simulate(key, new_ob("sheet", V, F, U), cols, frames=frames, **kw)
def thick(ob, t):
    """Gives a sheet its back side and rim."""
    m = ob.modifiers.new("s", 'SOLIDIFY'); m.thickness = t; m.offset = -1; m.use_quality_normals = True; return ob
def subdiv(ob, n=1): m = ob.modifiers.new("u", 'SUBSURF'); m.levels = m.render_levels = n; return ob
class Fine:
    """Keeps the smooth shading of a detailed object: coarse(n) reduces it to n triangles and copies the normals of the fine surface onto them."""
    def __init__(s, ob):
        from mathutils.bvhtree import BVHTree
        s.ob = ob; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = ob.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles(); s.have = len(ev.loop_triangles); s.hv = [v.co.copy() for v in ev.vertices]; s.hn = [v.normal.copy() for v in ev.vertices]; s.ht = [tuple(t.vertices) for t in ev.loop_triangles]; s.bv = BVHTree.FromPolygons(s.hv, s.ht, all_triangles=True); ob.evaluated_get(dg).to_mesh_clear()
    def coarse(s, want, mat="x", soft=0):
        """soft = angle in degrees: where the faces meet flatter than that, their corners look the same way (cloth without false creases); 0 = every corner keeps what it found."""
        m = decimated(s.ob, min(1, want / max(s.have, 1)), 0, mat)
        for f, vs in enumerate(m.F):
            P = [Vector(m.V[v]) for v in vs]; fn = (P[1] - P[0]).cross(P[2] - P[0]).normalized(); c = sum(P, Vector()) / len(P); ns = []
            for p in P:
                loc, n_, i, d = s.bv.find_nearest(p.lerp(c, .12) + fn * .002)
                if n_ is None or n_.dot(fn) < .1: ns.append(tuple(fn)); continue
                t = s.ht[i]; w = _bary(loc, *[s.hv[j] for j in t]); nn = sum((s.hn[j] * q for j, q in zip(t, w)), Vector()); nn = nn.normalized() if nn.length > 1e-6 else fn; nn = nn if nn.dot(fn) > .15 else (nn + fn * .8).normalized(); ns.append(tuple(nn))
            m.N[f] = ns
        if soft: _blend(m, math.cos(math.radians(soft)))
        return m
def _blend(m, least):
    """One normal for all corners of a vertex that hang together over smooth edges. Hems and sharp folds stay sharp."""
    P = [[Vector(m.V[v]) for v in f] for f in m.F]; fn = [(q[1] - q[0]).cross(q[2] - q[0]).normalized() for q in P]; at = {}; par = {}
    def find(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    for f, vs in enumerate(m.F):
        for i in range(len(vs)): at.setdefault(tuple(sorted((vs[i], vs[(i + 1) % len(vs)]))), []).append(f)
    for (a, b), fs in at.items():
        if len(fs) == 2 and fn[fs[0]].dot(fn[fs[1]]) > least: [par.__setitem__(find((fs[0], v)), find((fs[1], v))) for v in (a, b)]
    acc = {}
    for f, vs in enumerate(m.F):
        for i, v in enumerate(vs): e, g = P[f][i - 1] - P[f][i], P[f][(i + 1) % len(vs)] - P[f][i]; acc[find((f, v))] = acc.get(find((f, v)), Vector()) + Vector(m.N[f][i]) * (e.angle(g, 0) + .01)
    for f, vs in enumerate(m.F):
        n = [acc[find((f, v))].normalized() for v in vs]; m.N[f] = [tuple(q if q.dot(fn[f]) > .05 else (q + fn[f] * (.1 - q.dot(fn[f]))).normalized()) for q in n]
def _bary(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a; d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1); d = d00 * d11 - d01 * d01
    if abs(d) < 1e-14: return (1, 0, 0)
    v, w = (d11 * d20 - d01 * d21) / d, (d00 * d21 - d01 * d20) / d; v, w = max(0, min(1, v)), max(0, min(1, w)); return (max(0, 1 - v - w), v, w)

class Soft:
    """One simulated object ready for all LODs: soft.put(mb, matrix, material)."""
    def __init__(s, ob, tris=(900, 260, 60)): s.ob = ob; s.tris = tris; s.c = {}
    def mesh(s, lod):
        if lod not in s.c:
            if not hasattr(s, "fine"): s.fine = Fine(s.ob)
            want = s.tris[min(lod, len(s.tris) - 1)]; s.c[lod] = s.fine.coarse(want, soft=100) if want < s.fine.have else from_object(s.ob, "x")
        return s.c[lod]
    def put(s, mb, m, mat):
        o = s.mesh(mb.lod); q = o.M; o.M = [mat] * len(q); mb.merge(o, m); o.M = q
    def drop(s): me = s.ob.data; bpy.data.objects.remove(s.ob); bpy.data.meshes.remove(me)

# ------------------------------------------------------------------------------------------------ game meshes as decoration
_parts = {}
def _islands(V, T, least):
    """Triangles of the connected pieces that are at least `least` meters long (screws and springs cost triangles nobody sees)."""
    key = {}; vid = [key.setdefault((round(p[0], 4), round(p[1], 4), round(p[2], 4)), len(key)) for p in V]; par = list(range(len(key)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in T:
        a, b, c = find(vid[a]), find(vid[b]), find(vid[c]); par[b] = a; par[find(c)] = a
    lo, hi = {}, {}
    for v, p in zip(vid, V): r = find(v); q = lo.setdefault(r, list(p)); w = hi.setdefault(r, list(p)); [q.__setitem__(i, min(q[i], p[i])) or w.__setitem__(i, max(w[i], p[i])) for i in range(3)]
    ok = {r for r in lo if math.dist(lo[r], hi[r]) >= least}; return [i for i, t in enumerate(T) if find(vid[t[0]]) in ok]
def fitted(name, skip=("mag", "magx", "box", "belt", "rounds", "loader", "bolt_ammo", "coil", "dart", "string")):
    """Moving parts of a weapon that are separate meshes, with the place their socket gives them: [(mesh, (x, y, z) in our axes)]."""
    import struct
    f = os.path.join(ROOT, "data", "mesh", name + ".bfm"); out = []
    if not os.path.exists(f): return ()
    b = open(f, "rb").read(); _, _, _, _, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92 + 12 * nl + 56 * ns
    for k in range(nk):
        r = b[o + 64 * k:o + 64 * k + 64]; nm = r[:36].split(b"\0")[0].decode(errors="ignore"); x, y, z = struct.unpack_from("<3f", r, 36)
        if nm not in skip and os.path.exists(os.path.join(ROOT, "data", "mesh", f"{name}_{nm}.bfm")): out.append((f"{name}_{nm}", (round(x, 5), round(-z, 5), round(y, 5))))
    return tuple(out)
def game_part(name, tris, lod=2, extra=(), least=.012, see=None):
    """A finished game mesh (one of our own weapons) reduced for a shop display; see = direction it is looked at from, in its own axes. extra = [(mesh, offset)] parts that belong on it. Axes: barrel along +Y, up +Z."""
    k = (name, tris, lod, tuple(extra), least, see)
    if k in _parts: return _parts[k]
    sys.path.insert(0, os.path.join(ROOT, "art", "map")); import bfio
    out = MB(0, 1)
    for n, off in [(name, (0, 0, 0))] + list(extra):
        if not os.path.exists(os.path.join(ROOT, "data", "mesh", n + ".bfm")): print("     missing", n); continue
        d = bfio.mesh_data(n, lod); V = [(p[0] + off[0], -p[2] + off[1], p[1] + off[2]) for p in d["pos"]]; keep = np.array(_islands(V, d["tri"].tolist(), least), np.int64)
        if not len(keep): continue
        T = d["tri"][keep]; uv = d["uv0"]
        if see:                                              # the side that lies against the wall or the felt is left out
            q = np.array(V); c = np.cross(q[T[:, 1]] - q[T[:, 0]], q[T[:, 2]] - q[T[:, 0]]); c /= np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-12); f = c @ np.array(see) > -.12; T = T[f]; keep = keep[f]
            if not len(keep): continue
        ob = new_ob("gm", V, T, [[(uv[i][0], 1 - uv[i][1]) for i in t] for t in T]); names = d["names"]
        for m in [q[:-6] if q.endswith("_irons") else q for q in names]: ob.data.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        ob.data.polygons.foreach_set("material_index", np.array(d["mat"][keep], np.int32)); w = ob.modifiers.new("w", 'WELD'); w.merge_threshold = 1e-5
        for p in ob.data.polygons: p.use_smooth = True
        want = tris * len(T) / max(1, sum(1 for _ in T)) if not extra or n == name else max(60, int(tris * min(.35, len(T) / 2500 + .06))); m = Fine(ob).coarse(min(want, len(T)), None, soft=32); out.merge(m); me = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    _parts[k] = out; return out
GUN_VIEWS = dict(right=((0, 1, 0), (0, 0, 1), (1, 0, 0)), left=((0, -1, 0), (0, 0, 1), (-1, 0, 0)), top=((0, -1, 0), (1, 0, 0), (0, 0, 1)), under=((0, 1, 0), (1, 0, 0), (0, 0, -1)))          # right, up, toward the viewer
def game_card(name, d):
    """The same thing seen from afar: its true picture (sheet dp_guns) on a flat card; d = direction of the viewers in its own axes. Something that stands at an angle gets a second card across the first, so it never disappears."""
    k = (name, "card", tuple(round(q, 1) for q in d))
    if k in _parts: return _parts[k]
    out = MB(0, 1); at = {v: atlas()[f"gn_{name}_{v}"]["box"] for v in GUN_VIEWS if f"gn_{name}_{v}" in atlas()}; best = max(at, key=lambda v: Vector(GUN_VIEWS[v][2]).dot(d)); flat = Vector(GUN_VIEWS[best][2]).dot(d) > .85 and name.startswith("wpn_") or len(at) == 1; z0 = (at["left"][1] + at["left"][3]) / 2 if "left" in at else 0
    if not flat and name.startswith("wpn_"): sys.path.insert(0, os.path.join(ROOT, "art", "map")); import bfio; p = bfio.mesh_data(name, 2)["pos"]; z0 = float(np.median(p[p[:, 2] < p[:, 2].min() * .5][:, 1]))          # height of the barrel
    for v, (u0, w0, u1, w1) in at.items():
        if flat and v != best: continue
        U, W, N = (Vector(q) for q in GUN_VIEWS[v]); b = Vector((0, 0, z0 if v in ("top", "under") else 0)); out.quad(*(tuple(b + U * x + W * y) for x, y in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))), "dp_guns", rect=cell(f"gn_{name}_{v}"))
    _parts[k] = out; return out
