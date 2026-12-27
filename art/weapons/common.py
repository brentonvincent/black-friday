"""Black Friday - weapon toolkit: precise hard-surface modelling by script, unique UVs, map baking, preview renders, icons.

ONE COMMAND (plain python, it starts Blender and the GPU jobs itself, each through tools/gpu.sh):
    python3 art/weapons/common.py a_rifle                     all stages: geo bake paint shots icon
    python3 art/weapons/common.py a_rifle geo                 model + UV + export of data/mesh/*.bfm only (CPU, seconds)
    python3 art/weapons/common.py a_rifle geo clay            quick grey pictures while you shape things
    python3 art/weapons/common.py a_rifle paint shots --views hip,aim,left
Work files go to build/scratch/<role>/work (a_* -> weapons_a, b_* -> weapons_b, or $BF_ROLE), pictures to art/out/preview/<role>/.

A GUN SCRIPT looks like this (all numbers in MILLIMETRES; +Y muzzle, +Z up, +X right; origin = middle of the right-hand grip):
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import *
    g = Gun("wpn_example")
    body = prism(fillet([(-60, 40, 3), (90, 40, 3), (90, 72, 5), (-60, 72, 2)]), -14, 14)        # side profile (y, z[, corner radius]) pushed out along X
    cut(body, prism(rrect(20, 60, 44, 12, 2), 5, 40))                                          # boolean: ejection port
    g.add("body", body, "alu", bevel=.6, seg=2)                                              # material name, edge bevel in mm, bevel segments
    g.add("body", lathe([(0, 0), (0, 8), (.6, 8.6), (120, 8.6), (121, 7.6), (121, 0)], at=(0, 90, 58)), "steel")
    g.part("mag", origin=(0, 0, -45)); g.add("mag", box((0, 0, -40), (22, 32, 90)), "polymer", bevel=1)      # still modelled in gun space, at rest
    g.socket("muzzle", (0, 211, 58)); g.socket("eject", (15, 20, 60), fwd=(1, 0, .4))
    g.text("SKU 4405", at=(-14, 20, 60), side="L", size=3)                                    # engraving, painted into the textures
    g.finish()
Every part shares the gun's one texture set and one material (named like the gun). Rules that keep the result clean are in README.md.

Main functions (each returns a Blender object; booleans change the first argument and delete the cutters):
  profiles  fillet rrect stadium ngon arc mirror2            solids   prism box cyl tube lathe loft sweep hexbar
  booleans  cut join common                                   placing  move rot mirror dup place
  details   rail bolt pin counterbore cup grip ribs knurl_ring   assembly Gun(add part rail socket text label emboss groove stipple wear finish)
"""
import math, os, sys, json, subprocess, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SCRATCH = os.path.join(ROOT, "build", "scratch")             # temporary files, may be deleted at any time
VENV = os.path.expanduser("~/gen3d/.venv/bin/python")


def role_of(script):
    return os.environ.get("BF_ROLE") or ("weapons_b" if os.path.basename(script).startswith("b_") else "weapons_a")


def work_dir(script):
    d = os.path.join(SCRATCH, role_of(script), "work")
    os.makedirs(d, exist_ok=True)
    return d


def preview_dir(role):
    d = os.path.join(ROOT, "art", "out", "preview", "weapons" if role == "weapons_a" else role)
    os.makedirs(d, exist_ok=True)
    return d


try:
    import bpy, bmesh
    from mathutils import Matrix, Vector, Euler
    from mathutils.bvhtree import BVHTree
    sys.path.insert(0, os.path.join(ROOT, "art", "lib"))
    import bfexport as bx
except ImportError:                                                 # plain python: only the command line below is used
    bpy = None

# ====================================================================== 2D profiles: lists of (a, b)


def fillet(pts, step=24.0, tol=0.05):
    """Closed polygon from (a, b) or (a, b, radius) corners; rounded corners become arcs of at most `step` degrees per segment."""
    P = [(p[0], p[1], p[2] if len(p) > 2 else 0.0) for p in pts]
    n, out = len(P), []
    for i in range(n):
        p0, p1, p2 = np.array(P[i - 1][:2], float), np.array(P[i][:2], float), np.array(P[(i + 1) % n][:2], float)
        r = P[i][2]
        a, b = p0 - p1, p2 - p1
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if r <= 0 or la < 1e-9 or lb < 1e-9:
            out.append(tuple(p1)); continue
        a, b = a / la, b / lb
        cosang = np.clip(a @ b, -1, 1); ang = math.acos(cosang); turn = math.pi - ang
        if turn < math.radians(2):
            out.append(tuple(p1)); continue
        t = r / math.tan(ang / 2)
        lim = 0.499 * min(la, lb)
        if t > lim: t = lim; r = t * math.tan(ang / 2)
        c = p1 + (a + b) / np.linalg.norm(a + b) * (r / math.sin(ang / 2))
        s0, s1 = p1 + a * t - c, p1 + b * t - c
        st = min(math.radians(step), 2 * math.acos(max(-1, 1 - tol / max(r, tol)))) if r > tol else math.radians(step)
        k = max(1, int(math.ceil(turn / max(st, math.radians(7)))))
        a0 = math.atan2(s0[1], s0[0]); d = math.atan2(s1[1], s1[0]) - a0
        d = (d + math.pi) % (2 * math.pi) - math.pi
        for j in range(k + 1):
            th = a0 + d * j / k
            out.append((c[0] + r * math.cos(th), c[1] + r * math.sin(th)))
    res = []
    for p in out:
        if not res or math.hypot(p[0] - res[-1][0], p[1] - res[-1][1]) > 1e-4: res.append(p)
    if math.hypot(res[0][0] - res[-1][0], res[0][1] - res[-1][1]) < 1e-4: res.pop()
    return res


def rrect(ca, cb, w, h, r=0.0):
    """Rounded rectangle centred on (ca, cb)."""
    a, b = w / 2, h / 2
    return fillet([(ca - a, cb - b, r), (ca + a, cb - b, r), (ca + a, cb + b, r), (ca - a, cb + b, r)])


def stadium(a0, b0, a1, b1, r, seg=None):
    """Slot shape: a thick line with round ends from (a0, b0) to (a1, b1)."""
    seg = seg or (3 if r < 1.3 else 4 if r < 2.4 else 6 if r < 6 else 8)
    d = math.atan2(b1 - b0, a1 - a0); out = []
    for k in range(seg + 1): t = d + math.pi / 2 + math.pi * k / seg; out.append((a0 + r * math.cos(t), b0 + r * math.sin(t)))
    for k in range(seg + 1): t = d - math.pi / 2 + math.pi * k / seg; out.append((a1 + r * math.cos(t), b1 + r * math.sin(t)))
    return out


def ngon(ca, cb, r, n=6, rot=0.0):
    """Regular polygon, r = circumradius, rot in degrees."""
    return [(ca + r * math.cos(math.radians(rot) + 2 * math.pi * k / n), cb + r * math.sin(math.radians(rot) + 2 * math.pi * k / n)) for k in range(n)]


def arc(ca, cb, r, a0, a1, n=8):
    """Open arc in degrees."""
    return [(ca + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cb + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def curve2(pts, n=8, closed=False):
    """Smooth (Catmull-Rom) curve through points."""
    P = np.array(pts, float); m = len(P); out = []
    for i in range(m if closed else m - 1):
        g = lambda k: P[k % m] if closed else P[min(max(k, 0), m - 1)]
        p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    if not closed: out.append(tuple(P[-1]))
    return out


def mirror2(half):
    """Closed symmetric profile from the points with a >= 0, given bottom to top; mirrored over a = 0."""
    return list(half) + [(-a, b) for a, b in reversed(half) if abs(a) > 1e-6]


# ====================================================================== solids
def _ob(verts, faces, name="solid", recalc=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(float(c) for c in v) for v in verts], [], faces); me.update()
    if recalc:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


_AX = {"X": lambda t, a, b: (t, a, b), "Y": lambda t, a, b: (a, t, b), "Z": lambda t, a, b: (a, b, t)}


def prism(profile, lo, hi, axis="X", taper=None):
    """Push a closed profile out from lo to hi along an axis. Profile coordinates: X -> (y, z), Y -> (x, z), Z -> (x, y).
    taper=(scale_a, scale_b, ca, cb) scales the profile at `hi` around (ca, cb)."""
    f = _AX[axis]; n = len(profile)
    top = profile if taper is None else [((a - taper[2]) * taper[0] + taper[2], (b - taper[3]) * taper[1] + taper[3]) for a, b in profile]
    v = [f(lo, a, b) for a, b in profile] + [f(hi, a, b) for a, b in top]
    return _ob(v, [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])


def box(c, s):
    """Box from centre and size."""
    return prism([(c[1] - s[1] / 2, c[2] - s[2] / 2), (c[1] + s[1] / 2, c[2] - s[2] / 2), (c[1] + s[1] / 2, c[2] + s[2] / 2), (c[1] - s[1] / 2, c[2] + s[2] / 2)], c[0] - s[0] / 2, c[0] + s[0] / 2)


def box2(lo, hi):
    """Box from two corners."""
    return box([(a + b) / 2 for a, b in zip(lo, hi)], [abs(b - a) for a, b in zip(lo, hi)])


def lathe(profile, at=(0, 0, 0), axis="Y", seg=32, closed=False):
    """Turned part. profile = [(t, r), ...] along the axis, t relative to `at`. Ends with r = 0 close the shape; closed=True joins last to first (tubes)."""
    f = _AX[axis]; V, F, rings = [], [], []
    ph = -math.pi / 2
    for t, r in profile:
        if r < 1e-6: rings.append([len(V)]); V.append(f(t, 0, 0))
        else:
            rings.append(list(range(len(V), len(V) + seg)))
            V += [f(t, r * math.cos(ph + 2 * math.pi * k / seg), r * math.sin(ph + 2 * math.pi * k / seg)) for k in range(seg)]
    m = len(rings)
    for i in range(m if closed else m - 1):
        A, B = rings[i], rings[(i + 1) % m]
        if len(A) == 1 and len(B) == 1: continue
        for k in range(seg):
            k2 = (k + 1) % seg
            if len(A) == 1: F.append([A[0], B[k], B[k2]])
            elif len(B) == 1: F.append([A[k], A[k2], B[0]])
            else: F.append([A[k], A[k2], B[k2], B[k]])
    if not closed:                                                  # flat end caps when the profile does not reach the axis
        for r in (rings[0], rings[-1]):
            if len(r) > 1: F.append(list(r))
    ob = _ob([(x + at[0], y + at[1], z + at[2]) for x, y, z in V], F)
    ob["wrap"] = [*map(float, at), *{"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis]]
    return ob


def cyl(at, r, length, axis="Y", seg=24, ch=0.0, r2=None):
    """Cylinder starting at `at` and running `length` along the axis, chamfered ends (ch)."""
    r2 = r if r2 is None else r2
    p = [(0, 0)] + ([(0, r - ch), (ch, r)] if ch else [(0, r)]) + ([(length - ch, r2), (length, r2 - ch)] if ch else [(length, r2)]) + [(length, 0)]
    return lathe(p, at, axis, seg)


def tube(at, ro, ri, length, axis="Y", seg=32, ch=0.0):
    """Pipe with chamfered outer and inner rims."""
    p = [(0, ri + ch), (0, ro - ch), (ch, ro), (length - ch, ro), (length, ro - ch), (length, ri + ch), (length - ch, ri), (ch, ri)] if ch else [(0, ri), (0, ro), (length, ro), (length, ri)]
    return lathe(p, at, axis, seg, closed=True)


def hexbar(at, af, length, axis="Y", rot=30):
    """Hexagonal bar, af = width across flats."""
    f = {"X": (at[1], at[2]), "Y": (at[0], at[2]), "Z": (at[0], at[1])}[axis]; t = {"X": at[0], "Y": at[1], "Z": at[2]}[axis]
    return prism(ngon(f[0], f[1], af / math.sqrt(3), 6, rot), t, t + length, axis)


def loft(sections, wrap=None):
    """Skin a list of closed 3D loops (same number of points, same start). Good for grips, stocks and hand-shaped forms."""
    n = len(sections[0]); V = [p for s in sections for p in s]; m = len(sections)
    F = [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for i in range(m - 1) for k in range(n)]
    F += [list(range(n)), list(range(m * n - 1, (m - 1) * n - 1, -1))]
    ob = _ob(V, F)
    if wrap is None:
        a, b = np.mean(sections[0], 0), np.mean(sections[-1], 0); d = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        wrap = [*a, *d]
    ob["wrap"] = [float(x) for x in wrap]
    return ob


def superloop(center, u, v, ru, rv, p=2.5, n=28, ru2=None, rv2=None):
    """Super-ellipse loop: radius ru along u (ru2 on the -u side), rv along v; p 2 = ellipse, 4+ = boxy."""
    c, u, v = np.array(center, float), np.array(u, float), np.array(v, float); out = []
    for k in range(n):
        t = 2 * math.pi * k / n; cu, sv = math.cos(t), math.sin(t)
        a = (abs(cu) ** (2 / p)) * (ru if cu >= 0 or ru2 is None else ru2) * (1 if cu >= 0 else -1)
        b = (abs(sv) ** (2 / p)) * (rv if sv >= 0 or rv2 is None else rv2) * (1 if sv >= 0 else -1)
        out.append(tuple(c + u * a + v * b))
    return out


def sweep(path, r, seg=10, closed=False, squash=1.0):
    """Round bar along a 3D polyline (wire stocks, springs, sling loops)."""
    P = np.array(path, float); m = len(P); T = np.zeros_like(P)
    for i in range(m):
        a = P[(i - 1) % m] if closed or i > 0 else P[i]; b = P[(i + 1) % m] if closed or i < m - 1 else P[i]
        T[i] = (b - a) / max(np.linalg.norm(b - a), 1e-9)
    up = np.array((0, 0, 1.0)) if abs(T[0][2]) < .9 else np.array((1.0, 0, 0)); N = np.cross(T[0], up); N /= np.linalg.norm(N); V, F = [], []
    for i in range(m):
        if i: N = N - T[i] * (N @ T[i]); N /= np.linalg.norm(N)
        B = np.cross(T[i], N)
        V += [tuple(P[i] + r * (math.cos(2 * math.pi * k / seg) * N + squash * math.sin(2 * math.pi * k / seg) * B)) for k in range(seg)]
    for i in range(m if closed else m - 1):
        for k in range(seg): F.append([i * seg + k, i * seg + (k + 1) % seg, ((i + 1) % m) * seg + (k + 1) % seg, ((i + 1) % m) * seg + k])
    if not closed: F += [list(range(seg)), list(range(m * seg - 1, (m - 1) * seg - 1, -1))]
    return _ob(V, F)


def helix(at, r, pitch, turns, axis="Y", n=10):
    """Path of a coil spring for sweep()."""
    f = _AX[axis]
    return [tuple(np.array(f(pitch * k / n, r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n))) + np.array(at)) for k in range(int(turns * n) + 1)]


# ====================================================================== placing and booleans
def move(ob, d): ob.data.transform(Matrix.Translation(Vector(d))); _wrapfix(ob, lambda p: (p[0] + d[0], p[1] + d[1], p[2] + d[2]), lambda v: v); return ob


def _wrapfix(ob, fp, fv):
    if "wrap" in ob: w = list(ob["wrap"]); ob["wrap"] = [*fp(w[:3]), *fv(w[3:])]


def xform(ob, m):
    """Apply a 4x4 matrix to the shape itself."""
    m = Matrix(m); ob.data.transform(m)
    if m.determinant() < 0: ob.data.flip_normals()
    _wrapfix(ob, lambda p: tuple(m @ Vector(p)), lambda v: tuple((m.to_3x3() @ Vector(v)).normalized())); return ob


def rot(ob, deg, axis="X", about=(0, 0, 0)):
    c = Vector(about); return xform(ob, Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-c))


def dup(ob):
    o = ob.copy(); o.data = ob.data.copy(); bpy.context.scene.collection.objects.link(o); return o


def mirror(ob, axis="X"):
    """Mirrored copy (the original stays)."""
    s = [1, 1, 1]; s["XYZ".index(axis)] = -1; return xform(dup(ob), Matrix.Diagonal((*s, 1)))


def place(ob, at=(0, 0, 0), up=(0, 0, 1), fwd=None):
    """Move a shape modelled at the origin (its own +Z = outward, +Y = forward) to `at` with +Z along `up`."""
    z = Vector(up).normalized(); f = Vector(fwd) if fwd else (Vector((0, 1, 0)) if abs(z.y) < .9 else Vector((0, 0, 1)))
    y = (f - z * f.dot(z)).normalized(); x = y.cross(z); m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = Vector(at); return xform(ob, m)


def delete(*obs):
    for o in obs:
        me = o.data; bpy.data.objects.remove(o)
        if me and me.users == 0: bpy.data.meshes.remove(me)


def _bool(a, others, op, solver="MANIFOLD"):
    others = [o for x in others for o in (x if isinstance(x, (list, tuple)) else [x])]
    if not others: return a
    sig = lambda m: (len(m.polygons), len(m.vertices), round(sum(abs(c) for v in m.vertices for c in v.co), 3)); n0 = sig(a.data)
    for s in (solver, "EXACT"):
        for o in others: m = a.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = o; m.solver = s
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        me = bpy.data.meshes.new_from_object(a.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); a.modifiers.clear()
        if len(me.polygons) > 0 and (op != "DIFFERENCE" or sig(me) != n0): break
        print(f"[weapons] boolean {op} with {s} changed nothing or failed, " + ("trying EXACT" if s != "EXACT" else "check the cutter"))
    old = a.data; a.data = me; bpy.data.meshes.remove(old); delete(*others); _clean(a); return a


def _clean(ob, dist=2e-3, ang=0.25):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=bm.edges[:])
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(ang), use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:], delimit={'MATERIAL'})
    bm.to_mesh(ob.data); bm.free()


def cut(a, *b): return _bool(a, b, "DIFFERENCE")
def join(a, *b): return _bool(a, b, "UNION")
def common(a, *b): return _bool(a, b, "INTERSECT")


# ====================================================================== bevel that cannot explode
def _limits(bm, cand, w):
    """Largest safe bevel width per edge, so neighbouring bevels never run into each other."""
    lim = {e: w for e in cand}
    for f in bm.faces:
        L = f.loops[:]; n = len(L); ce = [l.edge in lim for l in L]
        if not any(ce): continue
        P = np.array([l.vert.co for l in L]); Q = np.roll(P, -1, 0); D = Q - P; ln = np.maximum(np.linalg.norm(D, axis=1), 1e-9); U = D / ln[:, None]
        N = np.array(f.normal)
        ang = np.array([math.pi - math.atan2(float(np.cross(U[i - 1], U[i]) @ N), float(U[i - 1] @ U[i])) for i in range(n)])      # interior angle at vertex i
        for i in range(n):
            if not ce[i]: continue
            e = L[i].edge; j0, j1 = (i - 1) % n, (i + 1) % n; c = 1e9
            # ends: the offset line gets shorter when both corners are bevelled too, or slides along an unbevelled neighbour
            sh = 0.0
            for a, j in ((ang[i], j0), (ang[j1], j1)):
                if ce[j]: sh += max(0.0, 1 / math.tan(max(a, .05) / 2))
                elif math.sin(a) > .05 and abs(a - math.pi) > .05: c = min(c, .9 * ln[j] * math.sin(a))
            if sh > 1e-6: c = min(c, .92 * ln[i] / sh)
            S = P[i] + U[i] * (ln[i] * np.linspace(.03, .97, 7))[:, None]
            for k in range(n):
                if k == i or k == j0 or k == j1: continue
                if n > 60 and min(np.linalg.norm(P[k] - P[i]), np.linalg.norm(P[k] - Q[i])) > ln[i] + ln[k] + 2.5 * w: continue
                t = np.clip((S - P[k]) @ U[k], 0, ln[k]); d = np.linalg.norm(S - P[k] - t[:, None] * U[k], axis=1).min()
                c = min(c, d * (.46 if ce[k] else .92))
            lim[e] = min(lim[e], c)
    for _ in range(4):                                              # smooth chains keep one width
        for v in bm.verts:
            es = [e for e in v.link_edges if e in lim]
            for i in range(len(es)):
                for j in range(i + 1, len(es)):
                    a = (es[i].other_vert(v).co - v.co).normalized(); b = (es[j].other_vert(v).co - v.co).normalized()
                    if a.dot(b) < -.8: m = min(lim[es[i]], lim[es[j]]); lim[es[i]] = min(lim[es[i]], m * 1.02); lim[es[j]] = min(lim[es[j]], m * 1.02)
    return lim


def bevel(ob, w=0.5, seg=1, angle=28.0, where=None, profile=0.5):
    """Bevel every edge sharper than `angle` degrees by w mm. Widths shrink locally where there is no room, and results are checked against the
    original surface, so slivers and spikes get repaired instead of shipped. where(co) -> False keeps an edge sharp, or returns a width factor."""
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    cand = []; k = {}
    for e in bm.edges:
        if len(e.link_faces) != 2: continue
        if e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(angle):
            s = 1.0
            if where: s = where((e.verts[0].co + e.verts[1].co) / 2); s = float(s) if not isinstance(s, bool) else (1.0 if s else 0.0)
            if s > 0: cand.append(e); k[e] = s
    if not cand: bm.free(); return ob
    lim = _limits(bm, cand, w); src = BVHTree.FromBMesh(bm); bm.edges.index_update()
    W = np.zeros(len(bm.edges), np.float32)
    for e in cand: x = min(lim[e], w * k[e]); W[e.index] = x if x > .035 else 0
    ends = {e.index: (e.verts[0].co.copy(), e.verts[1].co.copy()) for e in cand}
    bm.free(); wmax = float(W.max())
    if wmax <= 0: return ob
    a = me.attributes.get("bevel_weight_edge") or me.attributes.new("bevel_weight_edge", "FLOAT", "EDGE"); best = None
    for it in range(7):
        a.data.foreach_set("value", (W / wmax).astype(np.float32)); me.update()
        m = ob.modifiers.new("bv", "BEVEL"); m.limit_method = "WEIGHT"; m.edge_weight = "bevel_weight_edge"; m.width = wmax; m.segments = seg; m.offset_type = "OFFSET"
        m.use_clamp_overlap = False; m.profile = profile; m.miter_outer = "MITER_SHARP"; m.face_strength_mode = "FSTR_NONE"; m.loop_slide = False
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); r = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); ob.modifiers.clear()
        bad = []
        for p in r.polygons:
            if p.loop_total > 10: continue                          # the middle of a big outline may lie in a hole
            c = p.center.copy(); h = src.find_nearest(c)
            if h[0] is None: continue
            dd = (c - h[0]).dot(h[1])
            if dd > .03 or h[3] > 1.4 * wmax + .02 or (p.area > 1e-4 and p.normal.dot(h[1]) < -.2 and h[3] < .02): bad.append(tuple(c))
        for v in r.vertices:
            h = src.find_nearest(v.co)
            if h[0] is not None and ((v.co - h[0]).dot(h[1]) > .03 and h[3] > .03 or h[3] > 1.2 * wmax + .02): bad.append(tuple(v.co))
        if best is None or len(bad) < best[0]:
            if best: bpy.data.meshes.remove(best[1])
            best = (len(bad), r, bad[0] if bad else None)
        else: bpy.data.meshes.remove(r)
        if not bad: break
        B = np.array(bad); shrink = 0.0 if it >= 4 else .5; hit = 0
        for i, (p, q) in ends.items():
            if W[i] <= 0: continue
            p, q = np.array(p), np.array(q); d = q - p; L2 = max(float(d @ d), 1e-12); t = np.clip((B - p) @ d / L2, 0, 1)
            if np.linalg.norm(B - p - t[:, None] * d, axis=1).min() < 2.2 * max(W[i], .1): W[i] *= shrink; W[i] = W[i] if W[i] > .035 else 0; hit += 1
        if not hit or W.max() <= 0: break
        wmax = float(W.max())
    if best[0]: import traceback; f = [q for q in traceback.extract_stack() if os.path.basename(q.filename)[:2] in ("a_", "b_")]; print(f"[weapons] bevel: {best[0]} doubtful spots left, width {w}, line {f[-1].lineno if f else '?'}, near ({', '.join(f'{c:.0f}' for c in best[2])})")
    ob.data = best[1]
    if me.users == 0: bpy.data.meshes.remove(me)
    if "bevel_weight_edge" in ob.data.attributes: ob.data.attributes.remove(ob.data.attributes["bevel_weight_edge"])
    return ob


# ====================================================================== reusable details, modelled at the origin with +Z outward
RAIL_H = 9.4                                                         # top of the rail above the surface it sits on


def rail(y0, y1, at=(0, 0, 0), up=(0, 0, 1), width=21.0, first=2.6, base=None, pitch=10.0, slot=5.3, ch=.35, lugs=True):
    """Accessory rail along +Y from y0 to y1, on a surface at `at` (only x and z count when `up` is +-Z). Returns [base, lug, lug, ...]: add each with g.add.
    The working faces follow the usual 45 degree clamp shape so every optic and foregrip of ours fits."""
    w = width / 2; b0 = 0 if base is None else base; out = []
    if lugs:
        neck = [(-w + 2.9, b0), (w - 2.9, b0), (w - 2.9, 3.6), (-w + 2.9, 3.6)]
        out.append(prism([(neck[0][0], neck[0][1]), (neck[1][0], neck[1][1]), (w - 2.9, 3.4), (w - 3.6, 6.15), (-w + 3.6, 6.15), (-w + 2.9, 3.4)], y0, y1, "Y"))
        lug = [(-w + 2.9, 3.2), (w - 2.9, 3.2), (w, 5.9), (w, 7.0), (w - 2.4, 9.4), (-w + 2.4, 9.4), (-w, 7.0), (-w, 5.9)]
        y = y0 + first; ys = [(y0, y)] if first > 1.2 else []
        while y + slot < y1 - .8: a = y + slot; b = min(a + pitch - slot, y1); ys.append((a, b)); y += pitch
        for a, b in ys:
            if b - a > .8: out.append(prism(lug, a, b, "Y"))
    for o in out:
        if tuple(up) == (0, 0, 1): move(o, (at[0], 0, at[2]))
        else: place(o, at, up)
    return out


def bolt(at, out, d=5.0, h=None, kind="hex", seg=16, sink=0.0):
    """Machine screw head standing on a surface at `at`, pointing `out`. d = head diameter, sink = how deep it sits in its counterbore.
    kind: hex (socket cap), torx, slot, button (domed hex), pin (plain domed pin)."""
    r = d / 2; h = h if h is not None else (.62 * d if kind == "hex" else .42 * d if kind in ("button", "torx") else .3 * d); c = min(.12 * d, h * .4)
    if kind in ("button", "pin"): p = [(-.6, 0), (-.6, r), (h * .35, r), (h * .75, r * .86), (h, r * .55), (h, 0)]
    else: p = [(-.6, 0), (-.6, r), (h - c, r), (h, r - c), (h, 0)]
    o = lathe(p, axis="Z", seg=seg)
    if kind == "slot": cut(o, box((0, 0, h), (d * .17, d * 1.2, h * .9)))
    elif kind == "torx": cut(o, prism([(r * (.52 if k % 2 == 0 else .36) * math.cos(math.pi * k / 6), r * (.52 if k % 2 == 0 else .36) * math.sin(math.pi * k / 6)) for k in range(12)], h * .35, h + 1, "Z"))
    elif kind != "pin": cut(o, prism(ngon(0, 0, r * .56, 6, 30), h * .38, h + 1, "Z"))
    move(o, (0, 0, -sink)); return place(o, at, out)


def pin(at, out, d=4.0, h=.5): return bolt(at, out, d, h, "pin", 14)


def counterbore(at, out, d, depth):
    """Cutter for the recess around a bolt head."""
    return place(cyl((0, 0, -depth), d / 2, depth + 5, "Z", 20), at, out)


def knurl_ring(at, r, length, n=24, axis="Y", depth=.6):
    """Turned knob with real grip flutes (coarse); fine knurling belongs in the paint step (Gun.stipple)."""
    o = cyl(at, r, length, axis, 48, min(.6, length * .2)); f = _AX[axis]; cs = []
    for k in range(n):
        a = 2 * math.pi * k / n; c = cyl((0, 0, 0), depth * 1.5, length + 4, axis, 8); cs.append(move(c, np.array(at) + np.array(f(-2, (r + depth * .7) * math.cos(a), (r + depth * .7) * math.sin(a)))))
    return cut(o, *cs)


def cup(host, at, out, d=13.0, hole=9.4, depth=7.0, seg=22):
    """Sling socket: a steel cup pressed into a side. Cuts its seat into `host` and returns the cup, ready for g.add(..., "steel_dark")."""
    r, h = d / 2, hole / 2; c = lathe([(-depth, 0), (-depth, h), (.1, h), (.7, h + .6), (.7, r - .5), (.2, r), (-depth - 1, r), (-depth - 1, 0)], axis="Z", seg=seg); cut(host, place(cyl((0, 0, -depth - .9), r - .05, depth + 6, "Z", seg), at, out)); return place(c, at, out)


def grip_axis(rake):
    """Unit vectors of a pistol grip that leans back by `rake` degrees: up along the grip, forward across it."""
    a = math.radians(rake); return np.array((0, math.sin(a), math.cos(a))), np.array((0, math.cos(a), -math.sin(a)))


def grip(rake, table, p=2.7, n=28, sub=2):
    """Hand grip through stations (t, front, back, half width[, shift]) from top to bottom, smoothed in between. t runs up along the raked axis from the origin."""
    D, F = grip_axis(rake); T = np.array([(*r, 0.0)[:5] for r in table], float)[::-1]; P = np.array(curve2([tuple(r) for r in T], sub)) if sub > 1 else T
    return loft([superloop(D * t + F * sh, F, (1, 0, 0), a, w, p, n, ru2=b) for t, a, b, w, sh in P])


def on_grip(rake, pts):
    """(t up along the grip, f forward across it) -> (y, z) corners for Gun.stipple / Gun.groove on a raked grip."""
    D, F = grip_axis(rake); return [tuple((D * t + F * f)[1:]) for t, f in pts]


def ribs(y0, y1, n, z0, z1, x, w, d=1.0, lean=0.0):
    """Cutters for grip serrations on a side face: n slanted grooves of width w and depth d into the face at x (negative x = left side)."""
    out = []; s = 1 if x > 0 else -1
    for k in range(n):
        y = y0 + (y1 - y0) * (k + .5) / n; out.append(prism([(y - w / 2 - lean, z0), (y + w / 2 - lean, z0), (y + w / 2 + lean, z1), (y - w / 2 + lean, z1)], min(x - s * d, x + s * 5), max(x - s * d, x + s * 5)))
    return out


# ====================================================================== mesh arrays of a finished solid
def _finish(ob, hard=48.0):
    """n-gon mesh -> arrays with face-weighted normals: big flat faces stay flat, bevels and curves shade round."""
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-3)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-3, edges=bm.edges[:]); bm.normal_update()
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    lay = bm.faces.layers.int.new("ng"); bm.faces.index_update(); area = []; nor = []
    for f in bm.faces: f[lay] = f.index; area.append(f.calc_area()); nor.append(tuple(f.normal))
    area = np.array(area); nor = np.array(nor); hard = math.radians(hard)
    sharp = set()
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > hard: sharp.add(e)
    # corner normals from the fans of the n-gon mesh
    cn = {}
    for v in bm.verts:
        faces = list(v.link_faces); left = set(faces)
        while left:
            fan = []; st = [left.pop()]
            while st:
                f = st.pop(); fan.append(f)
                for e in f.edges:
                    if v in e.verts and e not in sharp:
                        for g in e.link_faces:
                            if g in left: left.discard(g); st.append(g)
            n = sum((nor[f.index] * (area[f.index] ** 1.0 + 1e-7) for f in fan), np.zeros(3)); l = np.linalg.norm(n); n = n / l if l > 1e-12 else nor[fan[0].index]
            for f in fan: cn[(v.index, f.index)] = n if n @ nor[f.index] > .15 else nor[f.index]
    bm.verts.index_update()
    tri = bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    V = np.array([tuple(v.co) for v in bm.verts]); T, N, G = [], [], []
    for f in bm.faces:
        if f.calc_area() < 1e-7: continue
        g = f[lay]; T.append([l.vert.index for l in f.loops]); G.append(g); N.append([cn.get((l.vert.index, g), nor[g]) for l in f.loops])
    bm.free()
    return dict(V=V, T=np.array(T, int), N=np.array(N, float), G=np.array(G, int), gn=nor, ga=area)


# ====================================================================== UV charts
def _charts(s, limit=52.0):
    """Planar charts grown from the biggest faces, or an unrolled wrap for turned and lofted shapes. Returns uv in mm per triangle corner and a chart id per triangle."""
    V, T, G, gn, ga = s["V"], s["T"], s["G"], s["gn"], s["ga"]; nt = len(T); uv = np.zeros((nt, 3, 2)); cid = -np.ones(nt, int); nc = 0
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); fa = np.linalg.norm(fn, axis=1) / 2; fn = fn / np.maximum(2 * fa, 1e-12)[:, None]
    ed = {}
    for i, t in enumerate(T):
        for a in range(3): e = (min(t[a], t[(a + 1) % 3]), max(t[a], t[(a + 1) % 3])); ed.setdefault(e, []).append(i)
    nb = [[] for _ in range(nt)]
    for fs in ed.values():
        for a in fs:
            for b in fs:
                if a != b: nb[a].append(b)
    todo = np.ones(nt, bool)
    if s.get("wrap") is not None:
        o, d = np.array(s["wrap"][:3]), np.array(s["wrap"][3:]); up = np.array((0, 0, 1.0)) if abs(d[2]) < .9 else np.array((0, 1.0, 0)); ex = np.cross(up, d); ex /= np.linalg.norm(ex); ez = np.cross(d, ex)
        R = V - o; t = R @ d; x, z = R @ ex, R @ ez; th = np.arctan2(x, z); rad = np.hypot(x, z); cen = V[T].mean(1) - o; rn = cen - np.outer(cen @ d, d); rl = np.linalg.norm(rn, axis=1); rn = rn / np.maximum(rl, 1e-9)[:, None]
        side = np.abs(fn @ d) < .82; outer = np.einsum("ij,ij->i", fn, rn) >= 0
        for grp in (side & outer, side & ~outer):
            ids = np.nonzero(grp)[0]; seen = set()
            for i0 in ids:
                if i0 in seen: continue
                comp = [i0]; seen.add(i0); q = [i0]
                while q:
                    i = q.pop()
                    for j in nb[i]:
                        if grp[j] and j not in seen: seen.add(j); comp.append(j); q.append(j)
                comp = np.array(comp); vi = np.unique(T[comp])
                b = ((th[vi] + math.pi) / (2 * math.pi) * 48).astype(int) % 48; rr = np.full(48, np.nan)
                for k in range(48):
                    m = b == k
                    if m.any(): rr[k] = rad[vi][m].mean()
                ok = ~np.isnan(rr); rr = np.interp(np.arange(48), np.nonzero(ok)[0], rr[ok], period=48); ta = (np.arange(48) + .5) / 48 * 2 * math.pi - math.pi
                pl = np.stack([rr * np.sin(ta), rr * np.cos(ta)], 1); st = np.linalg.norm(np.roll(pl, -1, 0) - pl, axis=1); arcl = np.concatenate([[0], np.cumsum(st)])
                tt = np.concatenate([ta, [ta[0] + 2 * math.pi]]); per = arcl[-1]
                f = lambda a: np.interp((a - ta[0]) % (2 * math.pi) + ta[0], tt, arcl) + np.floor((a - ta[0]) / (2 * math.pi)) * per
                tc = np.arctan2((cen[comp] @ ex), (cen[comp] @ ez)); tv = th[T[comp]]; tv = tc[:, None] + (tv - tc[:, None] + math.pi) % (2 * math.pi) - math.pi
                flip = 1.0 if grp[i0] and outer[i0] else -1.0
                uv[comp, :, 0] = f(tv) * flip; uv[comp, :, 1] = t[T[comp]] ; cid[comp] = nc; nc += 1; todo[comp] = False
                # cones and steps: stretch v by the true slope so texture density stays even
                sl = np.abs(fn[comp] @ d); k = 1 / np.sqrt(np.maximum(1 - (sl * fa[comp]).sum() / max(fa[comp].sum(), 1e-9) ** 1, .35)); uv[comp, :, 1] *= min(k, 1.25)
                if np.linalg.det(np.array([ex, d, np.cross(ex, d)])) < 0: uv[comp, :, 0] *= -1
    # planar charts, biggest original faces first
    order = np.argsort(-ga[G] - 1e-9 * np.arange(nt)); cl = math.cos(math.radians(limit)); hard = math.cos(math.radians(50))
    for i0 in order:
        if not todo[i0]: continue
        n0 = gn[G[i0]]; comp = [i0]; todo[i0] = False; q = [i0]
        while q:
            i = q.pop()
            for j in nb[i]:
                if todo[j] and fn[j] @ n0 > cl and fn[j] @ fn[i] > hard: todo[j] = False; comp.append(j); q.append(j)
        comp = np.array(comp); a = np.argmin(np.abs(n0)); u = np.cross(np.eye(3)[2] if abs(n0[2]) < .8 else np.eye(3)[0], n0); u /= np.linalg.norm(u); v = np.cross(n0, u)
        uv[comp, :, 0] = V[T[comp]] @ u; uv[comp, :, 1] = V[T[comp]] @ v; cid[comp] = nc; nc += 1
    return uv, cid, nc


def _tri_area2(uv): return ((uv[:, 1, 0] - uv[:, 0, 0]) * (uv[:, 2, 1] - uv[:, 0, 1]) - (uv[:, 2, 0] - uv[:, 0, 0]) * (uv[:, 1, 1] - uv[:, 0, 1])) / 2


# ====================================================================== assembly
class Gun:
    """Collects finished solids per part, then unwraps, exports and writes the work file for baking and painting."""

    def __init__(self, name, tex=2048, material=None, lods=((1.0, 4.0), (.42, 14.0), (.13, 1e9)), density=None):
        self.name, self.tex, self.material, self.lods = name, tex, material or name, lods
        self.parts = {"body": dict(origin=(0, 0, 0), name=name)}; self.solids = []; self.sockets = []; self.marks = []; self.t0 = time.time(); self.extra = {}; self.density = density; self.info = {}

    def part(self, key, origin, name=None, lods=None, socket=True):
        """Declare a moving part. origin = its resting point on the gun (gun space); the body gets a socket named `key` there."""
        self.parts[key] = dict(origin=tuple(float(c) for c in origin), name=name or f"{self.name}_{key}", lods=lods)
        if socket: self.socket(key, origin)

    def add(self, part, ob, mat, bevel=0.0, seg=1, angle=28.0, uv=1.0, hard=48.0, material=None, share=None, where=None, wrap="auto", tag=None, tone=0.0, limit=52.0, keep=False):
        """Finish a solid and put it on a part.
        mat: paint recipe (see common_paint.py): alu steel steel_dark blued polymer polymer_tan rubber wood brass copper glass_dark paint_* ...
        uv: texture density factor (1.3 for what the player stares at, .4 for hidden insides). share: solids with the same key and topology reuse one UV area
        (screws, rounds). material: engine material name when it is not the gun's own set (optic_glass, wpn_glow_green). where: see bevel(). tone: -1..1 darker/lighter."""
        if part not in self.parts: raise KeyError(f"declare part {part} first")
        w = list(ob["wrap"]) if (wrap == "auto" and "wrap" in ob) else (None if wrap in ("auto", None) else list(wrap))
        if bevel > 0: globals()["bevel"](ob, bevel, seg, angle, where)
        s = _finish(ob, hard); s.update(part=part, mat=mat, uvs=float(uv), material=material or self.material, share=share, wrap=w, tag=tag or "", tone=float(tone), limit=limit)
        self.solids.append(s)
        if not keep: delete(ob)
        return s

    def rail(self, part, y0, y1, at=(0, 0, 0), up=(0, 0, 1), mat="alu", uv=1.0, variants=5, numbers=0, tag="rail", material=None, width=21.0, bevel=.4):
        """rail() plus everything around it: bevelled lugs that share a few texture variants, and white numbers on every `numbers`-th lug."""
        top = at[2] + RAIL_H
        for i, r in enumerate(rail(y0, y1, at, up, width=width)):
            if i == 0: self.add(part, r, mat, bevel=.3, tag=tag, uv=uv * .7, material=material); continue
            c = [v.co.y for v in r.data.vertices]; a, b = min(c), max(c); num = numbers and i % numbers == 0 and b - a > 4.5 and tuple(up) == (0, 0, 1)
            self.add(part, r, mat, bevel=bevel, tag=tag, uv=uv, material=material, where=(lambda q: q.z > at[2] + 6.6) if tuple(up) == (0, 0, 1) else None, share=None if num else f"lug{part}{material}{i % variants}{b - a:.1f}{up[2]:.0f}")
            if num: self.text(str(i), (at[0] - 5.2, (a + b) / 2, top), "T", 2.7, 0, "white", "print", reach=.6, only=[tag], alpha=.85)

    def socket(self, name, at, fwd=(0, 1, 0), up=(0, 0, 1), on="body"):
        """Named attach point. fwd becomes the socket's forward (+Y in Blender, -Z in the game), up its up."""
        self.sockets.append((name, tuple(float(c) for c in at), tuple(fwd), tuple(up), on))

    # ---- marks: painted by common_paint.py, projected onto whatever faces the given side
    def _mark(self, **k): self.marks.append(k)

    def text(self, s, at, side="L", size=3.0, depth=.14, fill=None, font="engrave", align="center", rot=0.0, alpha=1.0, reach=3.0, only=None, spacing=1.0):
        """Engraved (depth > 0), raised (depth < 0) or printed (depth = 0) text. side: L R T(op) B(ottom) F(ront) K(back) or (normal, right) vectors.
        size = letter height mm; fill = None or a color name / linear rgb; reach = how far from the plane surfaces still receive it; only = tag of the solids to hit."""
        self._mark(kind="text", s=s, at=at, side=side, size=size, depth=depth, fill=fill, font=font, align=align, rot=rot, alpha=alpha, reach=reach, only=only, spacing=spacing)

    def label(self, image, at, side="L", w=20.0, h=10.0, rot=0.0, reach=2.0, wear=.4, only=None):
        """Sticker or printed plate. image = name of a drawing function in common_paint.LABELS, or a PNG path."""
        self._mark(kind="label", image=image, at=at, side=side, w=w, h=h, rot=rot, reach=reach, wear=wear, only=only)

    def emboss(self, image, at, side="L", w=20.0, h=10.0, depth=.16, fill=None, rot=0.0, reach=2.0, only=None, alpha=1.0):
        """A LABELS drawing (tag, wordmark) or PNG used as a stamp: cut in (depth > 0), raised (< 0) or only printed (0) in the ink `fill`."""
        self._mark(kind="emboss", image=image, at=at, side=side, w=w, h=h, depth=depth, fill=fill, rot=rot, reach=reach, only=only, alpha=alpha)

    def groove(self, pts, side="L", w=.5, depth=.25, reach=3.0, closed=False, only=None, at=None):
        """Thin engraved line (panel gap, mould line) through (a, b) points in the plane of that side: L/R -> (y, z), T/B -> (x, y), F/K -> (x, z)."""
        self._mark(kind="line", pts=[tuple(map(float, p)) for p in pts], side=side, w=w, depth=depth, reach=reach, closed=closed, only=only, at=at)

    def stipple(self, pts, side="L", style="stipple", pitch=1.3, depth=.22, reach=14.0, only=None, border=.8, at=None):
        """Grip texture inside a polygon of (a, b) points: stipple, diamond, lines, hexes, brick."""
        self._mark(kind="area", pts=[tuple(map(float, p)) for p in pts], side=side, style=style, pitch=pitch, depth=depth, reach=reach, only=only, border=border, at=at)

    def wear(self, at, r, amount=1.0, kind="rub"):
        """Local use mark: rub (coating polished off), dirt, soot, smudge (hand grease), brass (streaks behind the ejection port)."""
        self._mark(kind="wear", at=at, r=r, amount=amount, style=kind)

    # ---- output
    def cull(self):
        """Drop triangles nobody can ever see: no ray leaves them without hitting their own part (other parts may move away, so they do not count)."""
        rng = np.random.default_rng(3); H = rng.normal(size=(40, 3)); H /= np.linalg.norm(H, axis=1, keepdims=True); gone = total = 0
        k = (-.3, -.2, -.1, -.04, 0, .04, .1, .2, .3); L = np.array([(a, y, b) for a in k for b in k for y in (-1, 1)], float) if self.extra.get("clear_glass") else np.zeros((0, 3))      # sights: also look along the tube, where random rays rarely find the way out
        for key in self.parts:
            S = [s for s in self.solids if s["part"] == key]
            if not S: continue
            V, F, b = [], [], 0
            for s in S:                                              # what lies behind a lens can be seen
                if "glass" not in s["material"] or len(S) == 1: V.append(s["V"]); F.append(s["T"] + b); b += len(s["V"])
            tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist()); cast = tree.ray_cast
            for s in S:
                total += len(s["T"])
                if s["share"] is not None: continue
                P = s["V"][s["T"]]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); a = np.linalg.norm(n, axis=1); n /= np.maximum(a, 1e-12)[:, None]; m = P.mean(1); live = np.zeros(len(P), bool)
                for i in range(len(P)):
                    D = H * np.where(H @ n[i] < 0, -1, 1)[:, None] + n[i] * .1; D = np.concatenate([D, L[L @ n[i] > .01]]); pts = [m[i]] + [m[i] + (c - m[i]) * .93 for c in P[i]] + ([m[i] + (P[i][k] + P[i][k - 1] - 2 * m[i]) * .47 for k in range(3)] if a[i] > 60 else [])
                    for q in pts:
                        o = Vector(q + n[i] * .015)
                        for d in D:
                            if cast(o, Vector(d), 3000)[0] is None: live[i] = True; break
                        if live[i]: break
                if live.any() and not live.all(): gone += int((~live).sum()); s["T"], s["N"], s["G"] = s["T"][live], s["N"][live], s["G"][live]
        print(f"[weapons] {self.name}: dropped {gone} hidden triangles of {total}")

    def _see(self):
        """Returns f(solid, chart ids) -> density factor per chart: 1.25 for faces in front of the first-person camera, 1.0 for the other outsides, .55 for insides."""
        V, F, b = [], [], 0; hid = self.extra.get("hidden", [])
        for s in self.solids:
            if s["part"] in hid: continue
            V.append(s["V"]); F.append(s["T"] + b); b += len(s["V"])
        cast = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist()).ray_cast; rng = np.random.default_rng(5); H = rng.normal(size=(14, 3)); H /= np.linalg.norm(H, axis=1, keepdims=True)
        eye = next((np.array(k[1]) for k in self.sockets if k[0] == "iron_eye"), np.array(self.extra.get("eye", (0, -200, 60)), float)); h = self.extra.get("hold", {}); cams = [eye]
        if h: m = Matrix.Translation(Vector(h["pos"]) * 1000) @ Euler((math.radians(h.get("pitch", 0)), math.radians(h.get("roll", 0)), math.radians(h.get("yaw", 0)))).to_matrix().to_4x4(); cams.append(np.array(m.inverted().translation))
        cams.append(np.array((-260, eye[1] + 40, eye[2] + 60)))

        def f(s, cid, nc):
            P = s["V"][s["T"]]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); a = np.linalg.norm(n, axis=1); n /= np.maximum(a, 1e-12)[:, None]; w = np.ones(nc)
            for c in range(nc):
                i = np.nonzero(cid == c)[0]
                if not len(i): continue
                i = i[np.argsort(-a[i])[:10]]; tot = op = fp = 0.0
                for k in i:
                    q = P[k].mean(0) + n[k] * .02; o = Vector(q); D = H * np.where(H @ n[k] < 0, -1, 1)[:, None]; free = sum(cast(o, Vector(d), 2000)[0] is None for d in D) / len(D); see = 0.0
                    for e in cams:
                        d = e - q; L = np.linalg.norm(d); cs = d @ n[k] / L
                        if cs > .08 and cast(o, Vector(d / L), L)[0] is None: see = max(see, min(1, cs * 2.2))
                    tot += a[k]; op += a[k] * min(1, free / .3); fp += a[k] * see
                w[c] = .55 + .37 * op / tot + .33 * fp / tot
            return w
        return f

    def _layout(self):
        S = self.solids; charts = []; seen = {}; see = None if os.environ.get("BF_FAST") else self._see()
        for si, s in enumerate(S):
            if s["material"] != self.material and s["material"] not in self.extra.get("same_uv", ()):                      # foreign material: plain 0.1 m tiling, no atlas space
                uv, cid, nc = _charts(s); s["uv"] = uv * .01; s["cid"] = np.full(len(s["T"]), -1); continue
            k = s["share"]
            if k is not None and k in seen and len(S[seen[k]]["T"]) == len(s["T"]): s["same"] = seen[k]; continue
            uv, cid, nc = _charts(s, s["limit"]); s["cid"] = cid; s["cw"] = np.ones(nc) if see is None else see(s, cid, nc); uv = uv * s["cw"][cid][:, None, None]; s["uvmm"] = uv
            if k is not None: seen[k] = si
            for c in range(nc):
                m = cid == c; q = uv[m].reshape(-1, 2); ar = np.abs(_tri_area2(uv[m])).sum(); lo, hi = q.min(0), q.max(0)
                if ar < 1e-6: continue
                charts.append((si, c, lo, hi))
        tex = self.tex; use = sorted({c[0] for c in charts}); f = os.path.join(work_dir(sys.argv[sys.argv.index("-P") + 1] if "-P" in sys.argv else __file__), self.name + "_pack")
        np.savez(f + "_in.npz", uv=np.concatenate([S[i]["uvmm"] * S[i]["uvs"] for i in use]), chart=np.concatenate([S[i]["cid"] + i * 100000 for i in use]), tex=tex, pad=max(1.2, tex / 1280))
        r = subprocess.run([VENV, os.path.join(HERE, "common_pack.py"), f + "_in.npz", f + "_out.npz"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")})
        if r.returncode: raise SystemExit("[weapons] packing failed\n" + r.stdout)
        z = np.load(f + "_out.npz"); full, scale, fill = z["uv"].astype(float), float(z["scale"]), float(z["fill"]); os.remove(f + "_in.npz"); os.remove(f + "_out.npz"); off = 0
        for i in use: S[i]["uv"] = full[off:off + len(S[i]["T"])]; off += len(S[i]["T"])
        for s in S:
            if "same" in s: s["uv"] = S[s["same"]]["uv"]; s["cid"] = S[s["same"]]["cid"]; s["uvs"] = S[s["same"]]["uvs"]; s["cw"] = S[s["same"]]["cw"]
        a = scale
        self.info.update(texels_per_mm=round(float(a), 2), uv_fill=round(float(fill), 3)); print(f"[weapons] {self.name}: {len(charts)} charts, {a:.2f} texels/mm at density 1, {fill * 100:.0f}% of the sheet used")
        self._dens = a

    def _mesh(self, sel, name, origin):
        """One Blender mesh in metres from the chosen solids, with our normals and the attributes the baker needs."""
        V, T, N, U, A, M, mats, vo = [], [], [], [], [], [], [], 0; o = np.array(origin)
        for si in sel:
            s = self.solids[si]; V.append((s["V"] - o) * .001); T.append(s["T"] + vo); vo += len(s["V"]); N.append(s["N"]); U.append(s["uv"])
            if s["material"] not in mats: mats.append(s["material"])
            M.append(np.full(len(s["T"]), mats.index(s["material"]))); dens = self._dens * s["uvs"]; cid = s["cid"].astype(float)
            A.append(np.stack([np.full(len(s["T"]), si + 1.0), np.where(cid >= 0, cid + 1, 0), np.full(len(s["T"]), 1.0 / dens)], 1))
        V, T, N, U, A, M = (np.concatenate(x) for x in (V, T, N, U, A, M)); me = bpy.data.meshes.new(name)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).reshape(-1)); me.loops.add(len(T) * 3); me.loops.foreach_set("vertex_index", T.astype(np.int32).reshape(-1))
        me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32)); me.polygons.foreach_set("material_index", M.astype(np.int32)); me.update(calc_edges=True)
        for m in mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.uv_layers.new(name="UVMap"); me.uv_layers[0].data.foreach_set("uv", U.astype(np.float32).reshape(-1))
        a = me.attributes.new("ids", "FLOAT_VECTOR", "FACE"); a.data.foreach_set("vector", A.astype(np.float32).reshape(-1))
        me.shade_smooth(); me.normals_split_custom_set(N.reshape(-1, 3).astype(np.float32)); me.validate(clean_customdata=False); me.update(); return me

    def finish(self, export=True, cull=True):
        if cull and not os.environ.get("BF_FAST"): self.cull()
        self._layout(); out = {}; total = 0
        for key, p in self.parts.items():
            sel = [i for i, s in enumerate(self.solids) if s["part"] == key]
            if not sel: print(f"[weapons] warning: part {key} of {self.name} is empty"); continue
            me = self._mesh(sel, p["name"], p["origin"]); ob = bpy.data.objects.new(p["name"], me); bpy.context.scene.collection.objects.link(ob); out[key] = ob; socks = []
            for n, at, f, u, on in self.sockets:
                if on != key: continue
                f, u = Vector(f).normalized(), Vector(u).normalized(); u = (u - f * u.dot(f)).normalized(); m = Matrix((f.cross(u), f, u)).transposed(); loc = (np.array(at) - np.array(p["origin"])) * .001
                socks.append(bx.socket(n, tuple(loc), rot=m.to_euler()))
            bpy.context.view_layer.update()
            if export: total += bx.export_mesh(ob, p["name"], lods=p.get("lods") or self.lods, sockets=socks)
            for e in socks: bpy.data.objects.remove(e)
            ob.location = np.array(p["origin"]) * .001
        W = work_dir(sys.argv[sys.argv.index("-P") + 1] if "-P" in sys.argv else __file__); tris = sum(len(s["T"]) for s in self.solids)
        own = [i for i, s in enumerate(self.solids) if (s["cid"] >= 0).all() and "same" not in s]                                   # what lies in this gun's own sheet: the painter rasterizes it directly
        np.savez(os.path.join(W, self.name + ".npz"), pos=np.concatenate([self.solids[i]["V"][self.solids[i]["T"]] for i in own]).astype(np.float32), nrm=np.concatenate([self.solids[i]["N"] for i in own]).astype(np.float32), uv=np.concatenate([self.solids[i]["uv"] for i in own]).astype(np.float32),
                 sid=np.concatenate([np.full(len(self.solids[i]["T"]), i) for i in own]).astype(np.int32), cid=np.concatenate([self.solids[i]["cid"] for i in own]).astype(np.int32), mm=np.concatenate([1 / (self._dens * self.solids[i]["uvs"] * self.solids[i]["cw"][self.solids[i]["cid"]]) for i in own]).astype(np.float32))
        spec = dict(name=self.name, tex=self.tex, material=self.material, parts={k: dict(v, tris=sum(len(s["T"]) for s in self.solids if s["part"] == k)) for k, v in self.parts.items()}, sockets=self.sockets, marks=self.marks,
                    solids=[dict(part=s["part"], mat=s["mat"], tag=s["tag"], tone=s["tone"], wrap=s["wrap"], uvs=s["uvs"], material=s["material"], dup="same" in s) for s in self.solids], info=dict(self.info, tris=tris), extra=self.extra)
        json.dump(spec, open(os.path.join(W, self.name + ".json"), "w"), indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, self.name + ".blend"), compress=True)
        print(f"[weapons] {self.name}: {tris} triangles in {len(self.solids)} solids: " + ", ".join(f"{k} {v['tris']}" for k, v in spec["parts"].items()) + f"; {time.time() - self.t0:.1f} s")
        n = {}
        for s in self.solids: k = (s["part"], s["tag"], s["mat"]); n.setdefault(k, [0, 0]); n[k][0] += len(s["T"]); n[k][1] += 1
        print("[weapons]   most triangles: " + ", ".join(f"{k[0]}/{k[1]} {v[0]} ({v[1]})" for k, v in sorted(n.items(), key=lambda x: -x[1][0])[:16]))
        for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)                                   # the next gun of the same script starts with an empty scene
        for me in [m for m in bpy.data.meshes if m.users == 0]: bpy.data.meshes.remove(me)
        return list(out)


if bpy is not None and not bpy.data.filepath: bx.reset()


# ====================================================================== command line (plain python)
def main():
    import argparse
    ap = argparse.ArgumentParser(description="build weapons: geometry, bakes, textures, pictures")
    ap.add_argument("script", help="gun script without .py, e.g. a_rifle"); ap.add_argument("stages", nargs="*", default=[], help="geo clay bake paint shots icon world (default: geo bake paint shots icon; geo includes world)")
    ap.add_argument("--only", default="", help="comma list of gun names when the script builds several"); ap.add_argument("--views", default="", help="comma list, see common_bake.py VIEWS"); ap.add_argument("--with", dest="fit", default="", help="attachments to show, e.g. att_holo")
    ap.add_argument("--spp", type=int, default=0); ap.add_argument("--size", default=""); ap.add_argument("--suffix", default=""); ap.add_argument("--env", default="store"); ap.add_argument("--cpu", action="store_true", help="do not wait for the graphics card"); ap.add_argument("--fast", action="store_true", help="while shaping: keep hidden triangles, even texture density")
    a = ap.parse_args(); st = a.stages or ["geo", "bake", "paint", "shots", "icon"]; script = os.path.join(HERE, a.script.replace(".py", "") + ".py"); W = work_dir(script); gpu = os.path.join(ROOT, "tools", "gpu.sh"); bake = os.path.join(HERE, "common_bake.py")

    if a.fast: os.environ["BF_FAST"] = "1"

    def run(cmd, what):
        t = time.time(); print(f"--- {what}", flush=True); r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1"))
        keep = [l for l in r.stdout.splitlines() if l.startswith(("[weapons]", "[bx]", "[bake]", "[paint]", "[shot]")) or "Error" in l or "Traceback" in l or 'File "' in l or "line " in l[:12] or (l.startswith("    ") and r.returncode)]
        print("\n".join(keep if (r.returncode == 0 and "Traceback" not in r.stdout) else r.stdout.splitlines()[-40:]), flush=True); print(f"    {time.time() - t:.1f} s", flush=True)
        if r.returncode or "Traceback" in r.stdout: sys.exit(1)
    if "geo" in st: run(["blender", "-b", "--factory-startup", "-P", script, "--", *(["--only", a.only] if a.only else [])], f"geo {a.script}"); st = [x for x in st if x != "world"]; st.insert(st.index("geo") + 1, "world")
    src = open(script).read(); names = a.only.split(",") if a.only else [l.split('Gun("')[1].split('"')[0] for l in src.splitlines() if 'Gun("' in l and not l.strip().startswith("#")]
    for n in names:
        blend = os.path.join(W, n + ".blend")
        opts = [x for k in ("views", "fit", "size", "suffix", "env") if getattr(a, k) for x in ("--" + k, getattr(a, k))] + (["--spp", str(a.spp)] if a.spp else [])
        for s in st:
            if s in ("bake", "clay", "shots", "icon", "world"): cpu = a.cpu or s in ("clay", "icon", "world"); run([*([] if cpu else [gpu, "light"]), "blender", "-b", blend, "-P", bake, "--", s, n, W, role_of(script), *opts, *(["--cpu", "1"] if cpu else [])], f"{s} {n}")
            elif s == "paint": run([*([] if a.cpu else [gpu, "light"]), VENV, os.path.join(HERE, "common_paint.py"), n, W, *(["--cpu"] if a.cpu else [])], f"paint {n}")


if __name__ == "__main__": main()
