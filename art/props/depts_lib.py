"""Black Friday - modelling kit behind every art/props/depts_*.py script (runs inside Blender's Python).
A snapshot of retail_lib.py (the store fixtures kit), so both prop sets share one look; palette, names and extra helpers are the departments' own.

MB is a small mesh builder: parts are added with a material, metric UVs and a transform stack, once per level of detail.
publish() then does everything a store prop needs before it can ship:
  smooth normals weighted by face area and corner angle (so narrow chamfers read as rounded edges), vertex AO and dirt, a lightmap UV made of a
  few large flat charts that all LODs share, and the export through art/lib/bfexport.py.
Axes: Z up, front faces +Y, meters. Viewed from the front, +X is on the LEFT."""
import json, math, os, random, sys
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "lib")); sys.path.insert(0, os.path.join(HERE, "..", "textures"))
import atlas_uv as au
import bfexport as bx
from depts_names import PAL, PAL_MAT, pal_uv, cell, cell_m, sub, atlas, food
ROOT = bx.ROOT
TEX = os.path.join(ROOT, "art", "out", "tex")
SHOW = os.path.join(ROOT, "art", "out", "preview", "depts")

# UV repeats per meter (docs/ASSETS.md: 1 m tiles for building surfaces, wood and cardboard, 0.5 m for metal, plastic, cloth)
ONE_M = {"cardboard", "cardboard_print", "wood_pallet", "wood_laminate", "wood_dark", "concrete_polished", "concrete_rough", "asphalt_wet", "drywall", "cmu_block", "corrugated",
         "tile_white", "soil", "carpet", "shrinkwrap", "glass", "glass_dirty", "glass_lit", "lamp_tube", "lamp_red", "neon_orange", "dp_wood_light", "dp_wood_white", "dp_wood_gray", "dp_quartz", "dp_bark", "dp_glass_car", "dp_glass_case", "dp_glass_door"}
def per_m(mat): return 1.0 if mat in ONE_M else 2.0

AXES = {"X": (0, 1), "x": (0, -1), "Y": (1, 1), "y": (1, -1), "Z": (2, 1), "z": (2, -1)}
def _face_uv(axis, sign, p):
    """Flat projection as seen from outside the face: u to the viewer's right, v up."""
    if axis == 0: return (p[1] * sign, p[2])
    if axis == 1: return (-p[0] * sign, p[2])
    return (-p[0], -p[1] * sign)

def trs(loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    sc = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    return Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), Vector(sc))

def bend(pts, r, n=4):
    """Rounds the corners of a polyline with arcs of radius r (n segments each)."""
    P = [Vector(p) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; u = (a - b); v = (c - b); lu, lv = u.length, v.length
        if lu < 1e-6 or lv < 1e-6: continue
        u /= lu; v /= lv; cs = max(-1, min(1, u.dot(v))); half = math.acos(cs) / 2
        rr = r[i - 1] if isinstance(r, (list, tuple)) else r
        if rr <= 0 or half > math.pi / 2 - .02: out.append(b); continue
        t = min(rr / math.tan(half), lu * .49, lv * .49); rr = t * math.tan(half)
        cen = b + (u + v).normalized() * (rr / math.sin(half)); s = b + u * t - cen; e = b + v * t - cen; ang = math.pi - 2 * half
        for k in range(n + 1):
            f = k / n; out.append(cen + (s * math.sin((1 - f) * ang) + e * math.sin(f * ang)) / math.sin(ang))
    out.append(P[-1]); return out

class _At:
    def __init__(s, mb, m): s.mb, s.m = mb, m
    def __enter__(s): s.mb.stack.append(s.mb.stack[-1] @ s.m); return s.mb
    def __exit__(s, *a): s.mb.stack.pop()
class _Set:
    def __init__(s, mb, kv): s.mb, s.kv = mb, kv
    def __enter__(s): s.old = {k: getattr(s.mb, k) for k in s.kv}; [setattr(s.mb, k, v) for k, v in s.kv.items()]; return s.mb
    def __exit__(s, *a): [setattr(s.mb, k, v) for k, v in s.old.items()]

class MB:
    def __init__(s, lod=0, seed=0):
        s.lod = lod; s.rng = random.Random(seed); s.V = []; s.F = []; s.UV = []; s.M = []; s.S = []; s.D = []; s.W = []; s.L = []; s.N = {}
        s.stack = [Matrix.Identity(4)]; s.dirt = 0.0; s.wet = 0.0; s.lm = None; s.jit = True; s.under = False; s.occ = 1.0; s.O = []
    def at(s, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0): return _At(s, trs(loc, rot, scale))
    def mat(s, m): return _At(s, m)
    def set(s, **kv): return _Set(s, kv)                     # with mb.set(dirt=.4): ...
    def tris(s): return sum(len(f) - 2 for f in s.F)

    def add(s, verts, faces, uvs, mat, smooth=50, lm=None, normals=None):
        """verts in local space; faces counter-clockwise seen from outside; uvs = one list of (u, v) per face; mat = name or list per face."""
        m = s.stack[-1]; flip = m.determinant() < 0; b = len(s.V)
        s.V += [tuple(m @ Vector(v)) for v in verts]
        nm = m.to_3x3().inverted_safe().transposed() if normals is not None else None
        for i, f in enumerate(faces):
            uv = uvs[i] if uvs is not None else [(0, 0)] * len(f); f = [b + k for k in f]; nn = None
            if normals is not None: nn = [tuple((nm @ Vector(n)).normalized()) for n in normals[i]]
            if flip: f = f[::-1]; uv = list(uv)[::-1]; nn = nn[::-1] if nn else None
            if nn: s.N[len(s.F)] = nn
            mt = mat if isinstance(mat, str) else mat[i]
            if mt[0] == "@":                                 # '@red' = palette swatch; '@paper:red' / '@metal:red' / '@glow:red' pick the surface type
                kind, _, sw = mt[1:].rpartition(":"); cu, cv = pal_uv(sw); u0, v0 = uv[0]; uv = [(cu + max(-.008, min(.008, (u - u0) * .02)), cv + max(-.008, min(.008, (v - v0) * .02))) for u, v in uv]; mt = PAL_MAT[kind]
            s.F.append(tuple(f)); s.UV.append(list(uv)); s.M.append(mt); s.S.append(smooth); s.D.append(s.dirt); s.W.append(s.wet); s.O.append(s.occ); s.L.append(lm if lm is not None else s.lm)

    def _off(s, mat): return (s.rng.random(), s.rng.random()) if s.jit else (0.0, 0.0)

    def box(s, x0, x1, y0, y1, z0, z1, mat, bev=0.0, faces="xXyYzZ", rects=None, k=None, mats=None, smooth=50, off=None, turn=False, warp=None, lm=None):
        """Axis box from lo/hi. bev = chamfer width on edges whose two faces both exist. rects = {'Y': (u0, v0, u1, v1)} maps a whole face to a texture
        rectangle (left, bottom, right, top as seen from outside). turn swaps u and v (wood grain). warp(p) -> p deforms corners."""
        if s.lod >= 1: bev = 0.0 if s.lod >= 2 else bev if bev >= .006 else 0.0
        lo = (min(x0, x1), min(y0, y1), min(z0, z1)); hi = (max(x0, x1), max(y0, y1), max(z0, z1)); h = [(hi[i] - lo[i]) / 2 for i in range(3)]; c = [(hi[i] + lo[i]) / 2 for i in range(3)]
        bev = min(bev, min(h) * .9); have = {AXES[f]: f for f in faces}; k = k or per_m(mat if isinstance(mat, str) else mat[0]); du, dv = off or s._off(mat)
        inset = lambda a, sg: bev if (a, sg) in have else 0.0
        verts, vid = [], {}
        def vert(a, sg):                                     # sg = 3 signs, a = face axis the corner belongs to
            key = (a, sg) if bev > 0 else (0, sg)
            if key not in vid:
                p = [0, 0, 0]
                for i in range(3): p[i] = c[i] + sg[i] * (h[i] - (inset(i, sg[i]) if (i != a and bev > 0) else 0.0))
                vid[key] = len(verts); verts.append(warp(tuple(p)) if warp else tuple(p))
            return vid[key]
        def uvof(face, ps):
            a, sg = AXES[face]; out = []
            r = rects.get(face) if rects else None
            for p in ps:
                u, v = _face_uv(a, sg, p)
                if r:
                    ua, va = _face_uv(a, sg, lo); ub, vb = _face_uv(a, sg, hi); u0, u1 = min(ua, ub), max(ua, ub); v0, v1 = min(va, vb), max(va, vb); fa, fb = (u - u0) / max(u1 - u0, 1e-9), (v - v0) / max(v1 - v0, 1e-9)
                    if len(r) == 5: fa, fb = (fb, 1 - fa) if r[4] == "t" else (1 - fb, fa)                       # package tops and bottoms are stored turned
                    out.append((r[0] + (r[2] - r[0]) * fa, r[1] + (r[3] - r[1]) * fb))
                else: out.append(((v if turn else u) * k + du, (u if turn else v) * k + dv))
            return out
        base = lambda sgs, a: [tuple(c[i] + sg[i] * (h[i] - (inset(i, sg[i]) if (i != a and bev > 0) else 0.0)) for i in range(3)) for sg in sgs]
        F, U, M = [], [], []
        def emit(idx, pts, face, want):
            n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
            if n.dot(want) < 0: idx = idx[::-1]; pts = pts[::-1]
            F.append(tuple(idx)); U.append(uvof(face, pts)); M.append((mats or {}).get(face, mat))
        for f in faces:
            a, sg = AXES[f]; b_, c_ = [i for i in range(3) if i != a]; q = []
            for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                t = [0, 0, 0]; t[a] = sg; t[b_] = sb; t[c_] = sc; q.append(tuple(t))
            w = Vector((0, 0, 0)); w[a] = sg; emit([vert(a, t) for t in q], base(q, a), f, w)
        if bev > 0:
            pri = "YZXyxz"
            for a, b_ in ((0, 1), (0, 2), (1, 2)):
                c_ = 3 - a - b_
                for sa in (-1, 1):
                    for sb in (-1, 1):
                        if (a, sa) not in have or (b_, sb) not in have: continue
                        t0 = [0, 0, 0]; t0[a] = sa; t0[b_] = sb; t1 = list(t0); t0[c_] = -1; t1[c_] = 1; t0, t1 = tuple(t0), tuple(t1)
                        idx = [vert(a, t0), vert(a, t1), vert(b_, t1), vert(b_, t0)]; pts = [base([t0], a)[0], base([t1], a)[0], base([t1], b_)[0], base([t0], b_)[0]]
                        w = Vector((0, 0, 0)); w[a] = sa; w[b_] = sb; emit(idx, pts, min((have[(a, sa)], have[(b_, sb)]), key=pri.index), w)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        if all((i, q) in have for i, q in enumerate((sx, sy, sz))):
                            t = (sx, sy, sz); emit([vert(i, t) for i in range(3)], [base([t], i)[0] for i in range(3)], min((have[(i, t[i])] for i in range(3)), key=pri.index), Vector(t))
        s.add(verts, F, U, M, smooth, lm)

    def cbox(s, c, d, mat, **kw): s.box(c[0] - d[0] / 2, c[0] + d[0] / 2, c[1] - d[1] / 2, c[1] + d[1] / 2, c[2] - d[2] / 2, c[2] + d[2] / 2, mat, **kw)

    def segs(s, n, lo=3): return max(lo, n if s.lod == 0 else int(round(n * .55)) if s.lod == 1 else int(round(n * .34)))

    def rev(s, prof, mat, segs=16, a0=0.0, a1=360.0, rect=None, k=None, smooth=40, caps=(False, False), mats=None, lm=None, vrow=None, lo=3, off=None):
        """Surface of revolution about Z. prof = [(r, z), ...] bottom to top. rect wraps the texture (u0, v0, u1, v1) once around the swept angle;
        vrow = explicit v (0..1 inside rect) per profile point. mats = material per profile band."""
        n = s.segs(segs, lo); full = abs(a1 - a0) >= 359.9; k = k or per_m(mat); smooth = max(smooth, min(360 / n + 4, 88)) if (s.lod or n > 6) and full and smooth > 5 else smooth          # few sides, but still shaded round (six sides up close = a bolt)
        rmax = max(p[0] for p in prof); du, dv = off or s._off(mat); A = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + (0 if full else 1))]
        L = [0.0]
        for i in range(1, len(prof)): L.append(L[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        circ = max(1.0, round(2 * math.pi * rmax * k)) if full else math.radians(abs(a1 - a0)) * rmax * k
        verts, F, U, M, ring = [], [], [], [], []
        for r, z in prof:
            if r < 1e-6: ring.append([len(verts)] * len(A)); verts.append((0, 0, z)); continue
            ring.append(list(range(len(verts), len(verts) + len(A)))); verts += [(r * math.cos(a), r * math.sin(a), z) for a in A]
        def uv(i, j):
            f = i / n
            if rect: v = vrow[j] if vrow else L[j] / max(L[-1], 1e-9); return (rect[0] + (rect[2] - rect[0]) * f, rect[1] + (rect[3] - rect[1]) * v)
            return (f * circ + du, L[j] * k + dv)
        for j in range(len(prof) - 1):
            mm = mats[j] if mats else mat
            if mm is None: continue
            flat = rect is None and full and abs(prof[j + 1][1] - prof[j][1]) < .6 * abs(prof[j + 1][0] - prof[j][0])          # lids and flat rings: the texture lies flat on them instead of running round in a star
            for i in range(n):
                i2 = (i + 1) % len(A); q = [ring[j][i], ring[j][i2], ring[j + 1][i2], ring[j + 1][i]]; t = [(verts[o][0] * k + du, verts[o][1] * k + dv) for o in q] if flat else [uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)]
                if q[0] == q[1]: q = [q[0], q[2], q[3]]; t = [t[0], t[2], t[3]]
                elif q[2] == q[3]: q = q[:3]; t = t[:3]
                F.append(tuple(q)); U.append(t); M.append(mm)
        for e, on in enumerate(caps):
            if not on: continue
            r, z = prof[-e]; b = len(verts); verts += [(r * math.cos(a), r * math.sin(a), z) for a in A]; idx = list(range(b, b + len(A))); F.append(tuple(idx if e else idx[::-1]))
            U.append([((verts[q][0]) * k + du, (verts[q][1]) * k + dv) for q in F[-1]]); M.append((mats or [mat])[-1 if e else 0] if mats else mat)
        s.add(verts, F, U, M, smooth, lm)

    def cyl(s, p0, p1, r, mat, segs=12, r1=None, caps=(True, True), bev=0.0, **kw):
        """Cylinder or cone between two points."""
        a, b = Vector(p0), Vector(p1); d = b - a; h = d.length; r1 = r if r1 is None else r1
        q = Vector((0, 0, 1)).rotation_difference(d) if h > 1e-9 else Vector((0, 0, 1)).rotation_difference(Vector((0, 0, 1)))
        if s.lod >= 1: bev = 0
        prof = [(r, 0.0), (r1, h)]
        if bev > 0: prof = ([(r - bev, 0.0), (r, bev)] if caps[0] else [(r, 0.0)]) + ([(r1, h - bev), (r1 - bev, h)] if caps[1] else [(r1, h)])
        with s.mat(Matrix.Translation(a) @ q.to_matrix().to_4x4()): s.rev(prof, mat, segs, caps=caps, **kw)

    def tube(s, pts, r, mat, segs=8, closed=False, caps=False, k=None, smooth=70, lm=None, squash=None, lo=3, up=None):
        """Pipe swept along a polyline (use bend() first for rounded corners). squash = (a, b) makes an oval section."""
        P = [Vector(p) for p in pts]
        if s.lod >= 1 and len(P) > 4:                        # straighten small arcs in far LODs
            step = 2 if s.lod == 1 else 4
            if closed: P = P[::max(1, min(step, len(P) // (12 if s.lod == 1 else 8)))]      # rings stay round
            else: P = P[:1] + P[1:-1][::step] + P[-1:]
        n = s.segs(segs, lo); k = k or per_m(mat); m = len(P); du, dv = s._off(mat); T = []; smooth = max(smooth, 360 / n + 4) if (s.lod or n > 4) and not caps and smooth > 5 else smooth
        for i in range(m):
            a = P[(i - 1) % m] if (closed or i > 0) else P[i]; b = P[(i + 1) % m] if (closed or i < m - 1) else P[i]
            d1 = (P[i] - a); d2 = (b - P[i]); t = (d1.normalized() if d1.length > 1e-9 else Vector()) + (d2.normalized() if d2.length > 1e-9 else Vector()); T.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
        ref = Vector(up) if up else (Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))); nrm = (ref - T[0] * ref.dot(T[0])).normalized(); verts, L = [], [0.0]
        sq = squash or (1, 1)
        for i in range(m):
            if i:
                q = T[i - 1].rotation_difference(T[i]); nrm = (q @ nrm); nrm = (nrm - T[i] * nrm.dot(T[i])).normalized(); L.append(L[-1] + (P[i] - P[i - 1]).length)
            bn = T[i].cross(nrm); d1 = (P[i] - P[i - 1]).normalized() if (i > 0 or closed) and (P[i] - P[i - 1]).length > 1e-9 else T[i]; sc = 1 / max(.5, T[i].dot(d1)) if 0 < i < m - 1 or closed else 1.0
            for j in range(n):
                a = 2 * math.pi * (j + .5) / n; off = nrm * math.cos(a) * r * sq[0] + bn * math.sin(a) * r * sq[1]
                verts.append(P[i] + off * (1 + (sc - 1) * .5))
        circ = max(2 * math.pi * r * k, .02); F, U = [], []
        for i in range(m if closed else m - 1):
            i2 = (i + 1) % m; l0 = L[i]; l1 = L[i2] if i2 else L[-1] + (P[0] - P[-1]).length
            for j in range(n):
                j2 = (j + 1) % n; F.append((i * n + j, i * n + j2, i2 * n + j2, i2 * n + j)); U.append([(l0 * k + du, j / n * circ + dv), (l0 * k + du, (j + 1) / n * circ + dv), (l1 * k + du, (j + 1) / n * circ + dv), (l1 * k + du, j / n * circ + dv)])
        if caps and not closed:
            for e in (0, 1):
                b = len(verts); verts += verts[(m - 1) * n:(m - 1) * n + n] if e else verts[:n]; idx = list(range(b, b + n)); F.append(tuple(idx if e else idx[::-1])); U.append([(math.cos(q / n * 6.283) * r * k + du, math.sin(q / n * 6.283) * r * k + dv) for q in range(n)])
        s.add(verts, F, U, mat, smooth, lm)

    def quad(s, a, b, c, d, mat, rect=None, two=False, smooth=1, lm=None, div=1):
        """One flat card. Corners bottom-left, bottom-right, top-right, top-left as the viewer sees it."""
        A, B, C, D = map(Vector, (a, b, c, d)); k = per_m(mat); r = rect or (0, 0, (B - A).length * k, (D - A).length * k)
        s.grid(div, div, lambda u, v: A.lerp(B, u).lerp(D.lerp(C, u), v), mat, rect=r, smooth=smooth, two=two, lm=lm)

    def grid(s, nu, nv, fn, mat, rect=(0, 0, 1, 1), smooth=60, two=False, lm=None, uvfn=None, flip=False):
        """Surface patch: fn(u, v) -> point, u to the viewer's right, v up, front side toward the viewer."""
        verts = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]; F, U = [], []
        uv = uvfn or (lambda u, v: (rect[0] + (rect[2] - rect[0]) * u, rect[1] + (rect[3] - rect[1]) * v)); w = nu + 1
        for j in range(nv):
            for i in range(nu):
                f = (j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i); t = [uv(i / nu, j / nv), uv((i + 1) / nu, j / nv), uv((i + 1) / nu, (j + 1) / nv), uv(i / nu, (j + 1) / nv)]
                if flip: f = f[::-1]; t = t[::-1]
                F.append(f); U.append(t)
        s.add(verts, F, U, mat, smooth, lm)
        if two: s.add(verts, [f[::-1] for f in F], [t[::-1] for t in U], mat, smooth, lm)

    def profile(s, pts, x0, x1, mat, closed=False, caps=False, k=None, smooth=35, nx=1, rects=None, lm=None, mats=None):
        """Sheet-metal style: a polyline of (y, z) points pushed along X. The outside is on the left when walking along the points and looking from +X.
        rects = {segment index: (u0, v0, u1, v1)} pins a texture rectangle on one strip."""
        n = len(pts); k = k or per_m(mat); du, dv = s._off(mat); m = n if closed else n - 1; xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]; verts = [(x, p[0], p[1]) for x in xs for p in pts]; F, U, M = [], [], []; L = 0.0
        for j in range(m):
            j2 = (j + 1) % n; d = math.hypot(pts[j2][0] - pts[j][0], pts[j2][1] - pts[j][1])
            for i in range(nx):
                F.append((i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j)); r = (rects or {}).get(j)
                if r:                                        # seen from outside, +X is on the left
                    ua, ub = r[2] - (r[2] - r[0]) * i / nx, r[2] - (r[2] - r[0]) * (i + 1) / nx; ua, ub = (r[0] + (r[2] - r[0]) * (1 - i / nx), r[0] + (r[2] - r[0]) * (1 - (i + 1) / nx)); ua, ub = r[0] + r[2] - ua, r[0] + r[2] - ub
                    U.append([(ua, r[1]), (ua, r[3]), (ub, r[3]), (ub, r[1])])
                else: U.append([(xs[i] * k + du, L * k + dv), (xs[i] * k + du, (L + d) * k + dv), (xs[i + 1] * k + du, (L + d) * k + dv), (xs[i + 1] * k + du, L * k + dv)])
                M.append((mats or {}).get(j, mat))
            L += d
        s.add(verts, F, U, M, smooth, lm)
        if caps:
            for x, sg in ((x0, -1), (x1, 1)): s.poly([(x, p[0], p[1]) for p in pts], (sg, 0, 0), mat, k=k, lm=lm)

    def poly(s, pts, normal, mat, k=None, lm=None, uv=None):
        """Flat polygon (may be concave) facing `normal`."""
        k = k or per_m(mat); P = [Vector(p) for p in pts]; nn = Vector(normal).normalized(); a = max(range(3), key=lambda i: abs(nn[i])); sg = 1 if nn[a] > 0 else -1; T = tessellate_polygon([P]); F, U = [], []
        for t in T:
            if (P[t[1]] - P[t[0]]).cross(P[t[2]] - P[t[0]]).dot(nn) < 0: t = t[::-1]
            F.append(tuple(t)); U.append([uv(P[i]) if uv else tuple(q * k for q in _face_uv(a, sg, P[i])) for i in t])
        s.add(P, F, U, mat, 1, lm)

    def extrude(s, pts, z0, z1, mat, bev=0.0, top=True, bottom=True, smooth=35, k=None, mats=(None, None), lm=None, toprect=None):
        """Closed outline of (x, y) points, counter-clockwise from above, pushed up from z0 to z1. bev chamfers the top edge."""
        n = len(pts); k = k or per_m(mat); du, dv = s._off(mat); bev = 0 if s.lod >= 1 and bev < .006 else bev; P = [Vector((p[0], p[1])) for p in pts]; rings = [(P, z0), (P, z1 - bev)]
        if bev > 0:
            Q = []
            for i in range(n):
                d1 = (P[i] - P[i - 1]).normalized(); d2 = (P[(i + 1) % n] - P[i]).normalized(); n1 = Vector((-d1.y, d1.x)); n2 = Vector((-d2.y, d2.x)); b = n1 + n2; b = b / max(b.length_squared, .3) * 2; Q.append(P[i] + b * bev * (1 if b.length < 3 else .5))
            rings.append((Q, z1))
        verts = [(p.x, p.y, z) for R, z in rings for p in R]; F, U, L = [], [], 0.0
        for i in range(n):
            j = (i + 1) % n; d = (P[j] - P[i]).length
            for q in range(len(rings) - 1): F.append((q * n + i, q * n + j, (q + 1) * n + j, (q + 1) * n + i)); za, zb = rings[q][1], rings[q + 1][1] + (bev if q else 0); U.append([(L * k + du, za * k + dv), ((L + d) * k + du, za * k + dv), ((L + d) * k + du, zb * k + dv), (L * k + du, zb * k + dv)])
            L += d
        M = [mat] * len(F); top_ring = (len(rings) - 1) * n
        T = tessellate_polygon([[Vector((p.x, p.y, 0)) for p in rings[-1][0]]])
        x_ = [p.x for p in rings[-1][0]]; y_ = [p.y for p in rings[-1][0]]
        def tuv(p): return (toprect[2] - (toprect[2] - toprect[0]) * (p[0] - min(x_)) / (max(x_) - min(x_)), toprect[3] - (toprect[3] - toprect[1]) * (p[1] - min(y_)) / (max(y_) - min(y_))) if toprect else (-p[0] * k + du, -p[1] * k + dv)
        for t in T:
            a, b, c = (verts[top_ring + i] for i in t); t = tuple(t) if ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > 0 else tuple(t[::-1])
            if top: F.append(tuple(top_ring + i for i in t)); U.append([tuv(verts[top_ring + i]) for i in t]); M.append(mats[0] or mat)
            if bottom: F.append(tuple(i for i in t[::-1])); U.append([(verts[i][0] * k + du, -verts[i][1] * k + dv) for i in t[::-1]]); M.append(mats[1] or mat)
        s.add(verts, F, U, M, smooth, lm)

    def merge(s, o, m=None, keep_uv=True):
        """Appends another builder's parts through matrix m."""
        with s.mat(m or Matrix.Identity(4)):
            mm = s.stack[-1]; flip = mm.determinant() < 0; b = len(s.V); bf = len(s.F); s.V += [tuple(mm @ Vector(v)) for v in o.V]; nm = mm.to_3x3().inverted_safe().transposed()
            for i, f in enumerate(o.F):
                f = [b + k for k in f]; uv = o.UV[i]; nn = [tuple((nm @ Vector(n)).normalized()) for n in o.N[i]] if i in o.N else None
                if flip: f = f[::-1]; uv = uv[::-1]; nn = nn[::-1] if nn else None
                if nn: s.N[bf + i] = nn
                s.F.append(tuple(f)); s.UV.append(uv); s.M.append(o.M[i]); s.S.append(o.S[i]); s.D.append(max(o.D[i], s.dirt)); s.W.append(max(o.W[i], s.wet)); s.O.append(o.O[i] * s.occ); s.L.append(o.L[i] if s.lm is None else s.lm)

    def take(s, ob, mat=None, k=None, smooth=None):
        """Appends an evaluated Blender object (sculpts, cloth simulations). Keeps its UVs and normals."""
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg); me.transform(ob.matrix_world); uvl = me.uv_layers.active
        names = [m.name if m else "default" for m in me.materials] or ["default"]; V = [tuple(v.co) for v in me.vertices]; F, U, M, N = [], [], [], []
        for p in me.polygons: F.append(tuple(p.vertices)); U.append([tuple(uvl.data[l].uv) if uvl else (0, 0) for l in p.loop_indices]); M.append(mat or names[p.material_index]); N.append([tuple(me.loops[l].normal) for l in p.loop_indices])
        bpy.data.meshes.remove(me); s.add(V, F, U, M, smooth or 180, normals=None if smooth else N)

# ------------------------------------------------------------------------------------------------ finishing
def _noise(p, seed=0):
    """Value noise 0..1 on points (n x 3)."""
    i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); r = np.zeros(len(p))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177; h = (h ^ (h >> 16)) & 0xffff
                r += h / 65535. * np.where(dx, f[:, 0], 1 - f[:, 0]) * np.where(dy, f[:, 1], 1 - f[:, 1]) * np.where(dz, f[:, 2], 1 - f[:, 2])
    return r
def fbm(p, seed=0, oct=3): return sum(_noise(p * 2 ** o + o * 17.3, seed + o) * .5 ** (o + 1) for o in range(oct)) / (1 - .5 ** oct)

class Tri:
    """Triangulated arrays of one LOD (3 corners per triangle)."""
    def __init__(s, mb):
        if not mb.F: raise ValueError("empty mesh")
        V = np.array(mb.V, np.float64); T, U, fi, ci = [], [], [], []
        for i, f in enumerate(mb.F):
            for k in range(1, len(f) - 1): T.append((f[0], f[k], f[k + 1])); U.append((mb.UV[i][0], mb.UV[i][k], mb.UV[i][k + 1])); fi.append(i); ci.append((0, k, k + 1))
        s.T = np.array(T, np.int64); s.U = np.array(U, np.float64); s.face = np.array(fi); P = V[s.T]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); a2 = np.linalg.norm(cr, axis=1); ok = a2 > 1e-10
        s.T, s.U, s.face, P, cr, a2 = s.T[ok], s.U[ok], s.face[ok], P[ok], cr[ok], a2[ok]; ci = [c for c, o in zip(ci, ok) if o]
        s.V = V; s.P = P; s.fn = cr / a2[:, None]; s.area = a2 / 2; s.mat = np.array(mb.M)[s.face]; s.sm = np.cos(np.radians(np.minimum(np.array(mb.S, float) + .5, 180)))[s.face]; s.dirt = np.array(mb.D, float)[s.face]; s.wet = np.array(mb.W, float)[s.face]; s.occ = np.array(mb.O, float)[s.face]; s.lmd = [mb.L[f] for f in s.face]
        s.N = s._normals()
        if mb.N:
            for t, f in enumerate(s.face):
                n = mb.N.get(int(f))
                if n: s.N[t] = [n[ci[t][0]], n[ci[t][1]], n[ci[t][2]]]
    def _normals(s):
        """Corner normals: every face within the smoothing angle counts with its area times its angle at that corner. So a big face stays flat beside a narrow chamfer, and it does not matter how a quad is cut in two."""
        e1, e2 = s.P[:, [1, 2, 0]] - s.P, s.P[:, [2, 0, 1]] - s.P; corner = np.arctan2(np.linalg.norm(np.cross(e1, e2), axis=2), (e1 * e2).sum(2)).reshape(-1)
        nt = len(s.T); vi = s.T.reshape(-1); tri = np.repeat(np.arange(nt), 3); o = np.argsort(vi, kind="stable"); v = vi[o]; st = np.flatnonzero(np.r_[True, v[1:] != v[:-1]]); cnt = np.diff(np.r_[st, len(v)])
        reps = np.repeat(cnt, cnt); a = np.repeat(np.arange(len(v)), reps); base = np.repeat(np.repeat(st, cnt), reps); off = np.arange(len(a)) - np.repeat(np.r_[0, np.cumsum(reps)[:-1]], reps); b = base + off
        ca, cb = o[a], o[b]; ta, tb = tri[ca], tri[cb]; ok = (s.fn[ta] * s.fn[tb]).sum(1) >= np.minimum(s.sm[ta], .99999) - 1e-6
        acc = np.zeros((nt * 3, 3)); w = (s.area[tb] * corner[cb] * ok)[:, None] * s.fn[tb]; np.add.at(acc, ca, w); ln = np.linalg.norm(acc, axis=1, keepdims=True); acc = np.where(ln > 1e-12, acc / np.maximum(ln, 1e-12), np.repeat(s.fn, 3, 0)); return acc.reshape(-1, 3, 3)

SEE_THROUGH = ("glass", "shrinkwrap", "_mask", "lamp_", "dp_pvc", "dp_mesh", "dp_leaves", "dp_guns")
def bake_ao(t, others=(), length=.35, strength=1.0, rays=24, ground=True, seed=1, budget=60000):
    """Vertex occlusion by ray casting. The light is measured at points spread over all faces and at the corners; the corner values are then fitted (least squares) so that what is drawn between them comes closest to all of it.
    So a big panel is not as dark as its corners, small parts keep their dark joints, and every level of detail is equally bright. Points buried inside another solid do not count."""
    solid = np.array([not any(k in m for k in SEE_THROUGH) for m in t.mat]); tv = t.P[solid].reshape(-1, 3); polys = np.arange(len(tv)).reshape(-1, 3).tolist(); tv = tv.tolist(); nt = len(t.P)
    if ground: z = float(min(0.0, t.P[..., 2].min())) - 1e-4; b = len(tv); tv += [(-50, -50, z), (50, -50, z), (50, 50, z), (-50, 50, z)]; polys += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    for o in others: b = len(tv); q = o.reshape(-1, 3); tv += q.tolist(); polys += (np.arange(len(q)).reshape(-1, 3) + b).tolist()
    bvh = BVHTree.FromPolygons(tv, polys, all_triangles=True); rng = np.random.default_rng(seed)
    # one unknown per corner that looks the same way; points on the faces, more on big ones
    key = np.round(np.concatenate([t.P.reshape(-1, 3) * 2000, t.N.reshape(-1, 3) * 40], 1)).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); G = inv.reshape(-1, 3); ng = len(first)
    cnt = np.clip(np.round(t.area / max(t.area.sum() / budget, .03 ** 2)), 1, 14).astype(int); tri = np.repeat(np.arange(nt), cnt); k = np.arange(len(tri)) - np.repeat(np.r_[0, np.cumsum(cnt)[:-1]], cnt); u = (k * .7548776662 + np.repeat(rng.random(nt), cnt)) % 1; v = (k * .5698402910 + np.repeat(rng.random(nt), cnt)) % 1; f = u + v > 1; u, v = np.where(f, 1 - u, u), np.where(f, 1 - v, v)
    B = np.stack([1 - u - v, u, v], 1); B[np.repeat(cnt, cnt) == 1] = 1 / 3; E3 = np.eye(3)[first % 3] * .97 + .01; tri = np.r_[tri, first // 3]; B = np.r_[B, E3]; ns = len(tri) - ng
    pos = (t.P[tri] * B[..., None]).sum(1); nr = (t.N[tri] * B[..., None]).sum(1); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9); fn = t.fn[tri]; val = np.empty(len(tri)); ok = np.ones(len(tri))
    g = (np.arange(rays) + .5) / rays; r = np.sqrt(g); ph = np.arange(rays) * 2.399963; H = np.stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(1 - g)], 1); an = rng.random(len(tri)) * 6.2832
    ax = np.where(np.abs(nr[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); tx = np.cross(nr, ax); tx /= np.linalg.norm(tx, axis=1, keepdims=True); ty = np.cross(nr, tx); org = pos + fn * 8e-4 + nr * 4e-4; cast = bvh.ray_cast
    for i in range(len(tri)):
        c, s_ = math.cos(an[i]), math.sin(an[i]); D = (H[:, :1] * c - H[:, 1:2] * s_) * tx[i] + (H[:, :1] * s_ + H[:, 1:2] * c) * ty[i] + H[:, 2:] * nr[i]; D = D[D @ fn[i] > .02]; o = Vector(org[i]); occ = 0.; back = 0
        for d in D.tolist():
            loc, nn, _, dist = cast(o, d, length)
            if dist is not None:
                if dist < .05 and nn[0] * d[0] + nn[1] * d[1] + nn[2] * d[2] > 0: back += 1
                occ += 1 - (dist / length) ** 1.5
        val[i] = 1 - strength * occ / rays; ok[i] = back <= rays * .3
    # fit: sum of w (B x - val)^2, a little stiffness along the edges, bounded to .06 .. 1
    w = np.r_[(t.area / cnt)[tri[:ns]], np.bincount(G.ravel(), np.repeat(t.area / 3, 3), ng) * .20] * ok + 1e-12; I = G[tri]; e0, e1 = G.ravel(), G[:, [1, 2, 0]].ravel(); we = np.repeat(t.area, 3) * .006 + 1e-12; n_ = 3 * nt
    acc = lambda i, q: np.bincount(i, q, ng); rhs0 = acc(I.ravel(), (B * (w * val)[:, None]).ravel()); diag = acc(I.ravel(), (B * B * w[:, None]).ravel()) + acc(e0, we) + acc(e1, we)
    def A(x): q = (B * x[I]).sum(1) * w; d = (x[e0] - x[e1]) * we; return acc(I.ravel(), (B * q[:, None]).ravel()) + acc(e0, d) - acc(e1, d)
    x = np.full(ng, .7); fixed = np.zeros(ng, bool)
    for _ in range(4):
        free = ~fixed; res = (rhs0 - A(x)) * free; z = res / diag; p = z.copy(); rz = res @ z; r0 = rz + 1e-30
        for _ in range(120):
            if rz < r0 * 1e-9: break
            q = A(p) * free; a = rz / max(p @ q, 1e-30); x += a * p; res -= a * q; z = res / diag; r2 = res @ z; p = z + p * (r2 / rz); rz = r2
        out = (x > 1) | (x < .06); x = np.clip(x, .06, 1)
        if not (out & ~fixed).any(): break
        fixed |= out
    return x[G]

DIRS = [((0, 1), 1, 0), ((0, 1), -1, 0), ((1, 1), 1, 1), ((1, 1), -1, 1), ((2, 1), 1, 2), ((2, 1), -1, 2)]
def _proj(d, p):
    ax, sg = d // 2, 1 - 2 * (d % 2); p = np.asarray(p)
    if ax == 0: return np.stack([p[..., 1] * sg, p[..., 2]], -1), p[..., 0] * sg
    if ax == 1: return np.stack([-p[..., 0] * sg, p[..., 2]], -1), p[..., 1] * sg
    return np.stack([-p[..., 0], -p[..., 1] * sg], -1), p[..., 2] * sg

def _raster(uv, lo, res, w, h):
    """Cells whose center lies inside the triangle."""
    q = (uv - lo) / res; a, b, c = q; x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int), (w - 1, h - 1))
    if x1 < x0 or y1 < y0: return None
    X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(d) < 1e-9: return None
    e0 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / d; e1 = ((c[0] - b[0]) * (Y - b[1]) - (c[1] - b[1]) * (X - b[0])) / d; e2 = ((a[0] - c[0]) * (Y - c[1]) - (a[1] - c[1]) * (X - c[0])) / d; m = (e0 > -1e-6) & (e1 > -1e-6) & (e2 > -1e-6)
    if not m.any(): return None
    return (Y[m] - .5).astype(int) * w + (X[m] - .5).astype(int)

class Lightmap:
    """Few big charts: every connected patch is projected flat along its main axis; patches that would overlap go to another layer.
    Charts are remembered with their plane mapping, so lower LODs reuse exactly the same mapping.
    lm="l" marks parts that lie on a surface (nets, hems, piping): they share the pixels of what is under them, because a pixel of their own, or one hidden behind them, would only bleed darkness."""
    def __init__(s, t, margin=.018, tiny=.03):
        nt = len(t.T); want = np.array([{"x": 1, "X": 0, "y": 3, "Y": 2, "z": 5, "Z": 4}.get(l, -1) if l else -1 for l in t.lmd]); A = np.stack([t.fn[:, 0], -t.fn[:, 0], t.fn[:, 1], -t.fn[:, 1], t.fn[:, 2], -t.fn[:, 2]], 1); s.dir = np.where(want >= 0, want, A.argmax(1)); lay = np.array([l == "l" for l in t.lmd])
        par = np.arange(nt)
        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        seen = {}
        for i in range(nt):
            for v in t.T[i]:
                k = (int(v), int(s.dir[i])); j = seen.get(k)
                if j is None: seen[k] = i
                else:
                    a, b = find(i), find(j)
                    if a != b: par[a] = b
        root = np.array([find(i) for i in range(nt)]); s.charts = []; size = t.P.reshape(-1, 3).max(0) - t.P.reshape(-1, 3).min(0); res = max(float(size.max()) / 220, .004); s.of = np.full(nt, -1); total = t.area.sum(); late = []
        for d in range(6):
            sel = np.flatnonzero((s.dir == d) & ~lay)
            if not len(sel): continue
            uv, dep = _proj(d, t.P[sel]); lo = uv.reshape(-1, 2).min(0) - res; ext = uv.reshape(-1, 2).max(0) - lo + res; w, h = int(ext[0] / res) + 2, int(ext[1] / res) + 2; comps = {}
            for q, i in enumerate(sel): comps.setdefault(root[i], []).append(q)
            info = []
            for r, qs in comps.items():
                box = uv[qs].reshape(-1, 2); sz = box.max(0) - box.min(0)
                if max(sz) < tiny or t.area[sel[qs]].sum() < 2e-5 * total: late += [int(sel[q]) for q in qs]; continue
                cells = [c for c in (_raster(uv[q], lo, res, w, h) for q in qs) if c is not None]; cells = np.unique(np.concatenate(cells)) if cells else np.empty(0, int); info.append((-float(dep[qs].max()), -sz[0] * sz[1], qs, cells, box.min(0), box.max(0)))
            info.sort(key=lambda x: (round(x[0], 2), x[1])); layers = []
            for _, _, qs, cells, b0, b1 in info:
                for L in layers:
                    if len(cells) == 0 or L["occ"][cells].mean() < .03: break
                else: L = {"occ": np.zeros(w * h, bool), "items": []}; layers.append(L)
                L["occ"][cells] = True; L["items"].append([qs, b0, b1])
            for L in layers:                                 # split a layer into islands that are clearly apart
                gap = max(size.max() * .06, .02); isl = []
                for qs, b0, b1 in sorted(L["items"], key=lambda x: x[1][0]):
                    qs = list(qs); b0, b1 = b0.copy(), b1.copy(); go = True
                    while go:
                        go = False
                        for k in isl:
                            if (k[1] - gap < b1).all() and (b0 - gap < k[2]).all(): qs += k[0]; b0 = np.minimum(b0, k[1]); b1 = np.maximum(b1, k[2]); isl.remove(k); go = True; break
                    isl.append([qs, b0, b1])
                for qs, b0, b1 in isl: s.of[sel[qs]] = len(s.charts); s.charts.append(dict(dir=d, lo=b0, hi=b1, depth=float(dep[qs].mean())))
        if not s.charts: uv, dep = _proj(4, t.P); s.dir[:] = 4; s.of[:] = 0; b = uv.reshape(-1, 2); s.charts = [dict(dir=4, lo=b.min(0), hi=b.max(0), depth=0)]; late = []
        s._pack(margin); s.t = t; s.bv = {}
        for d in range(6):
            q = np.flatnonzero((s.dir == d) & (s.of >= 0))
            if len(q): s.bv[d] = (BVHTree.FromPolygons(t.P[q].reshape(-1, 3).tolist(), np.arange(len(q) * 3).reshape(-1, 3).tolist(), all_triangles=True), q)
        big = np.flatnonzero(s.of >= 0); s.any = (BVHTree.FromPolygons(t.P[big].reshape(-1, 3).tolist(), np.arange(len(big) * 3).reshape(-1, 3).tolist(), all_triangles=True), big); s.late = set(late)
    def _pack(s, margin):
        rects = [((c["hi"] - c["lo"]).clip(.004)) for c in s.charts]; order = sorted(range(len(rects)), key=lambda i: -min(rects[i])); lo, hi = math.sqrt(sum(r[0] * r[1] for r in rects)) * .9, sum(max(r) for r in rects) * 1.3 + .1; best = None
        def place(S):
            m = margin * S; sky = [(0.0, 0.0, S)]; out = {}            # skyline packing
            for i in order:
                w0, h0 = rects[i]; pick = None
                for rot in (0, 1):
                    w, h = (h0, w0) if rot else (w0, h0); w += m; h += m
                    for a in range(len(sky)):
                        x = sky[a][0]
                        if x + w > S + 1e-9: break
                        y = 0.; b = a; rem = w
                        while rem > 1e-9 and b < len(sky): y = max(y, sky[b][1]); rem -= sky[b][2]; b += 1
                        if y + h <= S + 1e-9 and (pick is None or (y + h, x) < pick[0]): pick = ((y + h, x), x, y, w, h, rot)
                if pick is None: return None
                _, x, y, w, h, rot = pick; out[i] = (x + m / 2, y + m / 2, rot); ns = []
                for sx, sy, sw in sky:
                    if sx + sw <= x + 1e-9 or sx >= x + w - 1e-9: ns.append((sx, sy, sw)); continue
                    if sx < x: ns.append((sx, sy, x - sx))
                    if sx + sw > x + w: ns.append((x + w, sy, sx + sw - x - w))
                ns.append((x, y + h, w)); sky = sorted(ns)
            return out
        for _ in range(26):
            mid = (lo + hi) / 2; r = place(mid)
            if r is None: lo = mid
            else: hi = mid; best = (mid, r)
        if best is None: best = (hi * 2, place(hi * 2))
        s.side, pos = best
        for i, c in enumerate(s.charts): c["at"] = pos[i]
        s.fill = sum(r[0] * r[1] for r in rects) / s.side ** 2
    def _uv(s, c, p):
        q, _ = _proj(c["dir"], p); q = np.clip(q, c["lo"], c["hi"]) - c["lo"]; x, y, rot = c["at"]
        if rot: q = np.stack([(c["hi"] - c["lo"])[1] - q[..., 1], q[..., 0]], -1)
        return (q + (x, y)) / s.side
    def apply(s, t, own=False):
        """UVs for every corner of t; own = t is the mesh the charts were made from."""
        out = np.empty((len(t.T), 3, 2)); want = np.array([{"x": 1, "X": 0, "y": 3, "Y": 2, "z": 5, "Z": 4}.get(l, -1) if l else -1 for l in t.lmd]); A = np.stack([t.fn[:, 0], -t.fn[:, 0], t.fn[:, 1], -t.fn[:, 1], t.fn[:, 2], -t.fn[:, 2]], 1); di = np.where(want >= 0, want, A.argmax(1))
        for i in range(len(t.T)):
            ci = int(s.of[i]) if own else -1
            if ci < 0:
                cen = Vector(t.P[i].mean(0)); d = int(di[i]); hit = None; small = own
                if t.lmd[i] == "l":                              # shares the pixels of the surface it lies on, if that faces the same way and is below it
                    r = s.bv[d][0].find_nearest(cen) if d in s.bv else (None,); small = True
                    if r[0] is not None and r[3] < .25 and (cen - r[0]).dot(Vector([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)][d])) > -.002 - .3 * r[3]: hit = (int(s.bv[d][1][r[2]]), 0, r[0]); small = False
                elif d in s.bv and not own:
                    r = s.bv[d][0].find_nearest(cen)
                    if r[0] is not None: hit = (int(s.bv[d][1][r[2]]), r[3], r[0])
                if hit is None or hit[1] > .25: r = s.any[0].find_nearest(cen); hit = (int(s.any[1][r[2]]), r[3], r[0]); small = True
                ci = int(s.of[hit[0]]); c = s.charts[ci]
                if small or c["dir"] != d: out[i] = s._uv(c, np.array(hit[2])); continue     # tiny part: one spot of the nearest big surface
            out[i] = s._uv(s.charts[ci], t.P[i])
        return out

def _to_mesh(name, t, ao, lm, dirt):
    me = bpy.data.meshes.new(name); n = len(t.T); V = t.P.reshape(-1, 3).astype(np.float32); me.vertices.add(3 * n); me.vertices.foreach_set("co", V.ravel()); me.loops.add(3 * n); me.loops.foreach_set("vertex_index", np.arange(3 * n, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, 3 * n, 3, dtype=np.int32))
    names = sorted(set(t.mat.tolist())); ix = {m: i for i, m in enumerate(names)}
    for m in names: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", np.array([ix[m] for m in t.mat], np.int32)); me.update(calc_edges=True)
    u = me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", t.U.reshape(-1).astype(np.float32))
    if lm is not None: l = me.uv_layers.new(name="LM"); l.data.foreach_set("uv", lm.reshape(-1).astype(np.float32))
    me.uv_layers.active = me.uv_layers["UVMap"]
    c = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); col = np.ones((3 * n, 4), np.float32); col[:, 0] = ao.reshape(-1); col[:, 1] = dirt.reshape(-1); col[:, 2] = np.repeat(t.wet, 3); c.data.foreach_set("color", col.ravel())
    a = me.attributes.new("custom_normal", 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set("vector", t.N.reshape(-1).astype(np.float32)); me.update(); return me

def dirt_of(t, ao, grime=.35, floor=.35, seed=3):
    """Dirt gathers in corners, near the floor and in blotches."""
    P = t.P.reshape(-1, 3); a = ao.reshape(-1); n = fbm(P * 5.0, seed); d = np.repeat(t.dirt, 3) + grime * np.clip(.92 - a, 0, 1) * 1.3 * (.5 + n) + floor * np.exp(-np.clip(P[:, 2], 0, None) / .10) * (.4 + n) + grime * .35 * np.clip(n - .5, 0, 1)
    return np.clip(d, 0, 1).reshape(-1, 3)

_known = set()
def known_materials():
    """Every material name of data/materials (a typo would show up as a gray part in the game)."""
    if not _known:
        d = os.path.join(ROOT, "data", "materials")
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                try: _known.update(json.load(open(os.path.join(d, f))))
                except ValueError: pass
    return _known
_eval0, _corn0 = bx._eval_mesh, bx._corners
def publish(name, lods, dist=(11, 27, 1e9), sockets=None, lm=True, ao_len=.35, ao=1.0, grime=.35, floor=.35, ground=True, margin=.018, others=(), quiet=False, min_ao=.0):
    """lods = [MB, MB, ...] from fine to coarse. sockets = {name: (location, rotation degrees)}. Writes data/mesh/<name>.bfm."""
    T = [Tri(m) for m in lods]; miss = {m for t in T for m in t.mat.tolist()} - known_materials()
    if miss: print("     UNKNOWN MATERIALS", sorted(miss))
    L = Lightmap(T[0], margin) if lm else None; meshes = []
    for i, t in enumerate(T):
        a = np.clip(bake_ao(t, others, ao_len, ao, 24, ground, budget=60000 if i == 0 else 24000) * t.occ[:, None], min_ao, 1); meshes.append(_to_mesh(f"{name}_l{i}", t, a, L.apply(t, i == 0) if L else None, dirt_of(t, a, grime, floor)))
    ob = bpy.data.objects.new(name, meshes[0]); bpy.context.scene.collection.objects.link(ob); empties = [bx.socket(n, l, None, [math.radians(x) for x in r]) for n, (l, r) in (sockets or {}).items()]; bpy.context.view_layer.update()
    side = L.side if L else 0
    bx._eval_mesh = lambda o, ratio, arm: meshes[int(ratio)].copy()
    def corners(o, me, bones):
        r = _corn0(o, me, bones)
        if L: r["area"] = .7 * side * side                   # the engine sizes the lightmap from area / fill: give it our real chart square
        return r
    bx._corners = corners; out = open(os.devnull, "w"); so = sys.stdout
    try:
        if quiet: sys.stdout = out
        n = bx.export_mesh(ob, name, lods=[(i, dist[i] if i < len(meshes) - 1 else 1e9) for i in range(len(meshes))], sockets=empties)
    finally: sys.stdout = so; bx._eval_mesh, bx._corners = _eval0, _corn0
    if L and not quiet: print(f"     lightmap {len(L.charts)} charts, square {L.side:.2f} m, fill {L.fill:.2f}")
    bpy.data.objects.remove(ob)
    for e in empties: bpy.data.objects.remove(e)
    for m in meshes: bpy.data.meshes.remove(m)
    return n

def from_object(ob, mat=None, lod=0, smooth=None): m = MB(lod); m.take(ob, mat, smooth=smooth); return m
def decimated(ob, ratio, lod=1, mat=None, keep=None, strength=40):
    """keep(point) -> 0..1: how freely triangles may go there (1 = like everywhere, 0 = as few as possible)."""
    d = ob.modifiers.new("d", 'DECIMATE'); d.ratio = ratio
    if keep:
        g = ob.vertex_groups.get("keep") or ob.vertex_groups.new(name="keep"); [g.add([v.index], float(keep(v.co)), 'REPLACE') for v in ob.data.vertices]; d.vertex_group = "keep"; d.vertex_group_factor = strength
    m = from_object(ob, mat, lod); ob.modifiers.remove(d); return m

# ------------------------------------------------------------------------------------------------ products
def pkg_rects(p): f, sd = au.pkg(p, "front"), au.pkg(p, "side"); return {"Y": f, "y": f, "X": sd, "x": sd, "Z": au.pkg(p, "top") + ("t",), "z": au.pkg(p, "bottom") + ("b",)}
def lid(mb, r, z, mat, full=False):
    """Flat disc; the half nobody sees is squared off."""
    n = 12 if full else mb.segs(5); A = [math.radians(-10 + (360 if full else 200) * i / n) for i in range(n + (0 if full else 1))]; P = [(r * math.cos(a), r * math.sin(a), z) for a in A] + ([] if full else [(-r * .9, -r * .7, z), (r * .9, -r * .7, z)]); mb.poly(P, (0, 0, 1), mat)
BODY = dict(sudden_suds=("lime", "white"), ghost_white=("milk", "blue"), grime_scene=("orange", "black"), lint_condition=("cyan", "pink"), load_bearing=("tag", "navy"), streaks_over=("wash", "red"), drain_thought=("dred", "yellow"), floor_show=("yellow", "green"),
            smear_campaign=("peanut", "red"), mild_panic=("salsa", "black"), pickle_dept=("pickle", "white"), slick_decision=("charcoal", "yellow"), weed_whisperer=("ivory", "green"))
def goods(mb, p, full=False, warp=None, faces=None):
    """One product standing at the origin, front +Y. full = visible from all sides (loose items); otherwise the hidden back is left out."""
    c = au.cell(p); k = c["kind"]; w, h, d = c["size_m"]; L = mb.lod
    if k == "box":
        if L == 2 and not full: mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "pkg", faces="Y", rects=pkg_rects(p)); return
        mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "pkg", bev=min(.003, d * .06) if w > .1 or full else 0, faces=faces or ("xXyYzZ" if full else "YXxZ"), rects=pkg_rects(p), warp=warp)
    elif k == "blister":
        r = pkg_rects(p); cx = lambda f, a, b: r["Y"][0] + (r["Y"][2] - r["Y"][0]) * f
        mb.box(-w / 2, w / 2, -.0015, .0, 0, h, "pkg", faces="Yy" if full else "Y", rects={"Y": r["Y"], "y": r["Y"]})
        if L < 2:
            x0, x1, y0, y1 = .16, .84, .12, .72; q = r["Y"]; u = lambda f: q[0] + (q[2] - q[0]) * f; v = lambda f: q[1] + (q[3] - q[1]) * f; A = lambda f: -w / 2 + (1 - f) * w; B = lambda f: h * f; dd = d - .004
            mb.box(A(x1), A(x0), 0, dd, B(y0), B(y1), "pkg", bev=.008, faces="YXxZz", rects={"Y": (u(x0), v(y0), u(x1), v(y1)), "X": (u(x0), v(y0), u(x0) + .004, v(y1)), "x": (u(x1) - .004, v(y0), u(x1), v(y1)), "Z": (u(x0), v(y1) - .004, u(x1), v(y1)), "z": (u(x0), v(y0), u(x1), v(y0) + .004)})
    elif k == "bag":
        f = au.pkg(p, "front"); n = (4, 5) if L == 0 else (2, 3) if L == 1 else (1, 1); sag = mb.rng.uniform(-.1, .1)
        def pos(a, b, sg=1): e = (1 - abs(2 * a - 1) ** 3.2) * (1 - abs(2 * b - 1) ** 5); wob = math.sin(a * 9 + sag * 40) * math.sin(b * 7) * .004 * e; x = -(a - .5) * w * (1 - .07 * e * (1 - abs(2 * b - 1))); return (x, sg * (d / 2 * e ** .75 * (1.12 - .5 * b + sag * a) + .001) + wob, h * b)
        mb.grid(*n, lambda a, b: pos(a, b), "pkg", rect=f, smooth=80)
        if full: mb.grid(*n, lambda a, b: pos(1 - a, b, -1), "pkg", rect=f, smooth=80)
    elif k in ("can", "jar"):
        r, lh = w / 2, h; lab = au.pkg(p, "label"); a0, a1, n, m = (0, 360, 12, 8) if full else (-10, 190, 5, 8); u = (lab[0], lab[1], lab[2], lab[3]) if full else (lab[0] + (lab[2] - lab[0]) * (.5 - 100 / 360), lab[1], lab[0] + (lab[2] - lab[0]) * (.5 + 100 / 360), lab[3])
        if full: a0, a1 = -90, 270
        if L == 2 and not full: mb.box(-r, r, 0, r * .8, 0, lh + .01, "pkg", faces="Y", rects={"Y": (lab[0] + (lab[2] - lab[0]) * .2, lab[1], lab[0] + (lab[2] - lab[0]) * .8, lab[3])}); return
        if k == "can":
            H = lh + .012; mb.rev([(r, .0), (r, H - .006)] if not full else [(r, .006), (r, H - .006)], "pkg", n, a0, a1, rect=u, smooth=60, lo=3)
            if full: mb.rev([(r * .93, .003), (r * .95, 0), (r, .006)], "@metal:lid", n, a0, a1, caps=(True, False))
            if not mb.under:
                if L == 0: mb.rev([(r, H - .006), (r * .95, H)], "@metal:lid", n, a0, a1)
                lid(mb, r * (.95 if L == 0 else 1), H - (.003 if L == 0 else .005), "@metal:lid", full)
        else:
            body, cap = BODY[p]; z0, z1 = .014, .014 + lh; mb.rev([(r * .97, 0), (r, z0)], "@" + body, n, a0, a1, caps=(full, False)); mb.rev([(r * 1.004, z0), (r * 1.004, z1)], "pkg", n, a0, a1, rect=u, smooth=60)
            mb.rev([(r, z1), (r * .84, z1 + .012)], "@" + body, n, a0, a1); mb.rev([(r * .87, z1 + .012), (r * .87, z1 + .032)], "@" + cap, n, a0, a1); lid(mb, r * .87, z1 + .032, "@" + cap, full)
    elif k in ("bottle", "jug", "spray"): vessel(mb, p, k, w / 2, h, full)
    elif k in ("bottle_flat", "jug_flat"):                   # square bottles: art covers the front, sides use the side strip
        body, cap = BODY[p]; r = pkg_rects(p); lab = (r["Y"], ); y = d / 2; z1 = h * .78
        if L == 2 and not full: mb.box(-w / 2, w / 2, -y, y, 0, h, "pkg", faces="Y", rects=r); return
        mb.box(-w / 2, w / 2, -y, y, 0, z1, "pkg", bev=.006, faces="xXyYzZ" if full else "YXxZ", rects=r, mats={"Z": "@" + body}); q = [(-w * .5, z1), (-w * .18, h * .92), (w * .18, h * .92), (w * .5, z1)]
        for sg in ((1, -1) if full else (1,)): mb.poly([(a, sg * y * .92, b) for a, b in q], (0, sg, 0), "@" + body)
        mb.quad((w * .5, -y, z1), (w * .5, y, z1), (w * .18, y * .8, h * .92), (w * .18, -y * .8, h * .92), "@" + body); mb.quad((-w * .5, y, z1), (-w * .5, -y, z1), (-w * .18, -y * .8, h * .92), (-w * .18, y * .8, h * .92), "@" + body)
        mb.cyl((w * .02, 0, h * .90), (w * .02, 0, h + .012), min(w, d) * .24, "@" + cap, 8, caps=(False, True), lo=5)

def vessel(mb, p, kind, r, lh, full=False, uv=None, mat="pkg", body=None, cap=None):
    """Round and oval bottles from a profile, with label, cap, handle or trigger."""
    L = mb.lod; lab = uv or au.pkg(p, "label"); body, cap = (body, cap) if body else BODY[p]; ov = {"jug": .66, "spray": .72}.get(kind, 1.0); a0, a1 = (-90, 270) if full else (-10, 190); n = 12 if full else 5; du = lab[2] - lab[0]; u = lab if full else (lab[0] + du * (.5 - 100 / 360), lab[1], lab[0] + du * (.5 + 100 / 360), lab[3])
    z0 = r * .22; z1 = z0 + lh
    if L == 2 and not full:
        mb.box(-r, r, 0, r * ov * .8, z0, z1, mat, faces="Y", rects={"Y": (lab[0] + du * .2, lab[1], lab[0] + du * .8, lab[3])}); mb.box(-r * .55, r * .55, 0, r * ov * .5, z1, z1 + r * 1.1, "@" + body, faces="Y"); return z1 + r * 1.1
    neck = {"bottle": .34, "jug": .36, "spray": .26}[kind]; sh = {"bottle": r * 1.15, "jug": r * .55, "spray": r * .8}[kind]; top = z1 + sh
    with mb.mat(Matrix.Diagonal((1, ov, 1, 1))):
        fine = L == 0 and full
        if L == 0 or full: mb.rev([(r * .9, 0), (r, z0 * .5), (r, z0)] if fine else [(r * .96, 0), (r, z0)], "@" + body, n, a0, a1, caps=(full, False), smooth=60)
        mb.rev([(r * 1.006, z0 if L == 0 or full else 0), (r * 1.006, z1)], mat, n, a0, a1, rect=u, smooth=60)
        mb.rev([(r, z1), (r * .90, z1 + sh * .34), (r * .56, z1 + sh * .74), (r * neck, top)] if fine else [(r, z1), (r * .78, z1 + sh * .5), (r * neck, top)] if L == 0 else [(r, z1), (r * neck, top)], "@" + body, n, a0, a1, smooth=80)
    c = r * neck * 1.25
    if kind == "spray":
        z = top + .016
        if L == 0: mb.rev([(c, top - .002), (c, top + .016)], "@" + cap, 7 if full else 5, 0, 360, lo=4)
        with mb.at((0, 0, z)):
            if L: mb.box(-.011, .011, -.030, .036, -.016, .024, "@" + cap, faces="YXxZ"); return z + .024
            mb.extrude([(-.011, -.030), (.011, -.030), (.012, .010), (.007, .034), (-.007, .034), (-.012, .010)], 0, .024, "@" + cap, bev=.004 if full else 0, bottom=full); mb.box(-.005, .005, .034, .040, .008, .018, "@red", faces="YZ"); mb.quad((.005, .012, -.030), (-.005, .012, -.030), (-.005, .020, .002), (.005, .020, .002), "@" + cap, two=True)
        return z + .024
    hc = r * (.34 if kind == "bottle" else .42)
    if fine: mb.rev([(c, top - .002), (c, top + hc * .85), (c * .9, top + hc)], "@" + cap, 10, 0, 360, caps=(False, True), lo=5)
    elif L == 0 or full: mb.rev([(c, top - .002), (c, top + hc)], "@" + cap, 5, a0, a1, smooth=60); lid(mb, c, top + hc, "@" + cap)
    else: mb.box(-c, c, -c * .7, c * .8, top - .002, top + hc, "@" + cap, faces="YZ")
    if kind == "jug" and L == 0:                             # side handle
        x = r * .62; mb.tube(bend([(-r * .30, 0, top - r * .10), (-x - r * .30, 0, top - r * .02), (-r * 1.12, 0, z1 + r * .10), (-r * .96, 0, z1 - lh * .10)], r * .22, 1 if not full else 3), r * .15, "@" + body, 4 if not full else 7, squash=(1, .8))
    return top + hc

# ------------------------------------------------------------------------------------------------ gravity
def _body(name, V, F, kind, shape, mass=1.0, m=None, fric=.75, margin=.002):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m is not None: o.matrix_world = m
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add(type=kind); b = o.rigid_body; b.collision_shape = shape; b.mass = mass; b.friction = fric; b.restitution = .05; b.use_margin = True; b.collision_margin = margin; b.linear_damping = .15; b.angular_damping = .3; o.select_set(False); return o
def solid(w, h, d, round_=False):
    """Collision hull of an item standing on the origin."""
    if round_: n = 10; V = [(w / 2 * math.cos(i * math.tau / n), d / 2 * math.sin(i * math.tau / n), z) for z in (0, h) for i in range(n)]; return V, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return [(x * w / 2, y * d / 2, z * h) for z in (0, 1) for y in (-1, 1) for x in (-1, 1)], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
def settle(items, statics=(), frames=110, floor=True, gravity=(0, 0, -9.81)):
    """items = [(w, h, d, round?, start matrix, mass)], statics = [MB or (verts, faces)]. Drops everything and returns where it came to rest."""
    sc = bpy.context.scene; made = []
    if sc.rigidbody_world is None: bpy.ops.rigidbody.world_add()
    rw = sc.rigidbody_world
    if rw.collection is None: rw.collection = bpy.data.collections.new("rb")
    rw.substeps_per_frame = 12; rw.solver_iterations = 30; rw.point_cache.frame_start = 1; rw.point_cache.frame_end = frames + 5; sc.frame_start = 1; sc.frame_end = frames + 5; sc.gravity = gravity; sc.frame_set(1)
    for q in statics: V, F = (q.V, q.F) if isinstance(q, MB) else q; made.append(_body("s", V, F, 'PASSIVE', 'MESH'))
    if floor: made.append(_body("f", [(x * 6, y * 6, z) for z in (-.5, 0) for y in (-1, 1) for x in (-1, 1)], solid(1, 1, 1)[1], 'PASSIVE', 'BOX'))
    obs = []
    for w, h, d, rd, m, mass in items: V, F = solid(w, h, d, rd); c = Vector((0, 0, h / 2)); obs.append(_body("i", [Vector(v) - c for v in V], F, 'ACTIVE', 'CONVEX_HULL', mass, m @ Matrix.Translation(c)))
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); out = [o.evaluated_get(dg).matrix_world.copy() @ Matrix.Translation((0, 0, -it[1] / 2)) for o, it in zip(obs, items)]
    for o in obs + made: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    bpy.ops.rigidbody.world_remove(); return out
def loose(p, rng, lo, hi, z, fns=None):
    """One start entry for settle(): product p somewhere in the box lo..hi, tumbled."""
    fn = (fns or {}).get(p); w, h, d = fn.size if fn else au.cell(p)["size_m"]; d = d or w; k = "box" if fn and not getattr(fn, "round", False) else "can" if fn else au.cell(p)["kind"]
    return (w, h, d, k in ("can", "jar", "bottle", "jug", "spray"), trs((rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1]), z), (rng.uniform(-90, 90), rng.uniform(-90, 90), rng.uniform(0, 360))), max(.1, w * h * d * 300))

# ------------------------------------------------------------------------------------------------ atlases
def load_json(path, default=None):
    try: return json.load(open(os.path.join(ROOT, path)))
    except (OSError, ValueError): return default
def px_rect(r, w, h=None):
    """Pixel rectangle (x, y, w, h) from the top left -> uv rectangle (left, bottom, right, top)."""
    h = h or w; return (r[0] / w, 1 - (r[1] + r[3]) / h, (r[0] + r[2]) / w, 1 - r[1] / h)

def args():
    """Names after '--' on the command line; empty = everything."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def run(table):
    """table = {mesh name: function}; builds the ones named on the command line, or all."""
    import time; want = args(); bx.reset(); bad = []
    for n, f in table.items():
        if want and not any(n == w or (w.endswith("*") and n.startswith(w[:-1])) for w in want): continue
        t = time.time(); f(); print(f"     {n} {time.time() - t:.1f} s", flush=True)
    return bad
