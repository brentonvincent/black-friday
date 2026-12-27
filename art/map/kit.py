"""Mesh kit for the building: makes engine meshes (.bfm) straight from numpy, without Blender, so the whole store can be rebuilt in seconds.
Everything is in GAME axes (+X east, +Y up, +Z south), meters, faces counter-clockwise seen from outside.
  m = Mesh("arch_door", lods=(20, 1e9), lm=8)          lods = distance up to which each level is used; lm = lightmap texels per meter it is meant for (0 = no lightmap UV)
  m.box(0, 1, 0, 2, 0, .1, "metal_white", bevel=.01)    m.only = (0,)  ->  what follows exists in level 0 only
  with m.at(3, 0, 1, yaw=90): ...                       local axes for the next parts, texture scale stays metric
  m.save()
Lightmap UV: every flat piece becomes a rectangle in meters ("chart"); all pieces keep one scale and are packed into the unit square. All levels share the same charts."""
import os, math, struct
from contextlib import contextmanager
import numpy as np
from bfio import ROOT, MESH_DIR, MESH_MAGIC, rot_yaw, rot_pitch, rot_roll
AX = {"x": (0, -1), "X": (0, 1), "y": (1, -1), "Y": (1, 1), "z": (2, -1), "Z": (2, 1)}
# texture directions per facing: (u axis, v axis), so nothing is mirrored and "up" in the image is up on the wall
UVAX = {"X": ((0, 0, -1), (0, 1, 0)), "x": ((0, 0, 1), (0, 1, 0)), "Z": ((1, 0, 0), (0, 1, 0)), "z": ((-1, 0, 0), (0, 1, 0)), "Y": ((1, 0, 0), (0, 0, -1)), "y": ((1, 0, 0), (0, 0, 1))}
UVM = {k: np.array(v, float) for k, v in UVAX.items()}
ONE_M = {"concrete_polished", "concrete_rough", "asphalt_wet", "drywall", "cmu_block", "corrugated", "tile_white", "soil", "carpet", "glass", "glass_dirty", "glass_lit", "wood_pallet", "wood_laminate", "wood_dark", "cardboard", "cardboard_print", "shrinkwrap", "lamp_tube", "lamp_red", "neon_orange", "leaves", "sign", "sign_lit", "sign_mask", "pkg"}
def per_m(mat): return 1.0 if mat in ONE_M or mat.startswith("arch_") else 2.0      # UV units per meter: 1 for building materials, 2 for metal, plastic and cloth (docs/ASSETS.md)

def oct16(n):
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); p = n[:, :2] / np.abs(n).sum(1, keepdims=True); neg = n[:, 2] < 0
    q = (1 - np.abs(p[:, ::-1])) * np.where(p >= 0, 1.0, -1.0); p[neg] = q[neg]; return np.round(np.clip(p, -1, 1) * 32767).astype("<i2")
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)
def frame(d, up=(0, 1, 0)):
    """Two directions across d."""
    d = unit(d); up = np.array(up, float); up = np.array([1.0, 0, 0]) if abs(d @ unit(up)) > .99 else up; a = unit(np.cross(d, up)); return a, np.cross(a, d)

class Mesh:
    def __init__(s, name, lods=(1e9,), lm=8.0, dirt=.2):
        s.name, s.lods, s.lm = name, lods, lm; s.pad = 2.5 / lm if lm else 0; s.B = []; s.only = None; s.charts = {}; s.grp = 0; s.sock = []; s.dirt = dirt; s.R = np.eye(3); s.T = np.zeros(3); s.flat = None
    # ---- placement
    @contextmanager
    def at(s, x=0, y=0, z=0, yaw=0, pitch=0, roll=0, R=None):
        r, t = s.R, s.T; q = R if R is not None else rot_yaw(math.radians(yaw)) @ rot_pitch(math.radians(pitch)) @ rot_roll(math.radians(roll)); s.T = t + r @ np.array([x, y, z], float); s.R = r @ q
        try: yield s
        finally: s.R, s.T = r, t
    @contextmanager
    def lod(s, *k):
        o = s.only; s.only = k
        try: yield s
        finally: s.only = o
    @contextmanager
    def flatten(s, axis):
        """Small parts: everything inside shares ONE lightmap rectangle, seen along this axis (X x Y y Z z)."""
        o = s.flat; s.grp += 1; s.flat = (s.grp, axis)
        try: yield s
        finally: s.flat = o
    # ---- raw faces
    def faces(s, P, mat, U=None, N=None, C=None, charts=None, uvs=1.0):
        """P: (n, k, 3) corners, k = 3 or 4. U: (n, k, 2) in material units with v up, or None = by facing, metric. C: colors (ao, dirt, wet), broadcast. charts: list of (key, axis letter) per face, or None = one per plane."""
        P = np.asarray(P, float); P = P[None] if P.ndim == 2 else P; n, k = P.shape[:2]
        g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) if k == 3 else np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); ln = np.linalg.norm(g, axis=1, keepdims=True); ok = ln[:, 0] > 1e-10
        if not ok.all():
            P = P[ok]; g = g[ok]; ln = ln[ok]; U = None if U is None else np.asarray(U)[ok]; N = None if N is None else np.asarray(N)[ok]; C = np.asarray(C)[ok] if C is not None and np.ndim(C) == 3 and len(C) == n else C; charts = [c for c, o in zip(charts, ok) if o] if isinstance(charts, list) else charts; n = len(P)
            if n == 0: return
        g = g / ln; ai = np.abs(g).argmax(1); letters = ["XYZ"[i] if g[j, i] > 0 else "xyz"[i] for j, i in enumerate(ai)]
        if U is None: M = np.stack([UVM[c] for c in letters]); U = np.einsum("nkd,ncd->nkc", P, M) * per_m(mat) * uvs
        U = np.asarray(U, float); U = np.broadcast_to(U, (n, k, 2)); N = np.broadcast_to(g[:, None], (n, k, 3)) if N is None else np.broadcast_to(np.asarray(N, float), (n, k, 3))
        C = np.broadcast_to(np.array([1.0, s.dirt, 0.0]) if C is None else np.asarray(C, float), (n, k, 3))
        W = P @ s.R.T + s.T; N = N @ s.R.T; idx = np.zeros(n, int)
        if s.lm:
            if s.flat: charts = [s.flat] * n
            elif charts is None:
                s.grp += 1; d = np.round(np.einsum("nd,nd->n", P[:, 0], g), 2); charts = [((s.grp, c, d[j]) if abs(g[j, ai[j]]) > .97 else (s.grp, *np.round(g[j], 1)), g[j] if abs(g[j, ai[j]]) <= .97 else c) for j, c in enumerate(letters)]
            for j, (key, ax) in enumerate(charts):
                if key not in s.charts:
                    if isinstance(ax, str): u, v = UVM[ax]
                    else: u = unit(np.cross((0, 1, 0), ax)) if abs(ax[1]) < .99 else np.array([1.0, 0, 0]); v = np.cross(ax, u)
                    s.charts[key] = dict(i=len(s.charts), u=s.R @ u, v=s.R @ v, lo=np.full(2, 1e9), hi=np.full(2, -1e9))
                c = s.charts[key]; q = np.stack([W[j] @ c["u"], W[j] @ c["v"]], 1); c["lo"] = np.minimum(c["lo"], q.min(0)); c["hi"] = np.maximum(c["hi"], q.max(0)); idx[j] = c["i"]
        s.B.append(dict(P=W, U=U, N=N, C=C, mat=mat, only=s.only, ch=idx))
    def quad(s, a, b, c, d, mat, U=None, **kw): s.faces(np.array([[a, b, c, d]], float), mat, None if U is None else np.array([U], float), **kw)
    # ---- parts
    def box(s, x0, x1, y0, y1, z0, z1, mat, bevel=0.0, skip="", mats=None, C=None, uvs=1.0, shift=(0, 0, 0), _g=None):
        """Axis box. skip: faces left out ("y" = underside). bevel: rounded-looking edges (shading only bends inside the bevel), nearest level only."""
        if bevel and s.only is None and len(s.lods) > 1:
            s.grp += 1; g = s.grp
            with s.lod(0): s.box(x0, x1, y0, y1, z0, z1, mat, bevel, skip, mats, C, uvs, shift, g)
            with s.lod(*range(1, len(s.lods))): s.box(x0, x1, y0, y1, z0, z1, mat, 0, skip, mats, C, uvs, shift, g)
            return
        lo, hi = np.minimum((x0, y0, z0), (x1, y1, z1)).astype(float), np.maximum((x0, y0, z0), (x1, y1, z1)).astype(float); s.grp += 1; g = _g or s.grp; b = min(bevel, (hi - lo).min() * .45); mats = mats or {}; sh = np.array(shift, float)
        by = {}
        def put(P, key, m, N=None):
            U = (np.asarray(P) + sh) @ UVM[key].T * per_m(m) * uvs; q = by.setdefault((m, len(P)), [[], [], [], []]); q[0].append(P); q[1].append(U); q[2].append(np.broadcast_to(unit(np.cross(P[1] - P[0], P[2] - P[0])) if N is None else N, (len(P), 3))); q[3].append(((g, key), key))
        ax = {}; B = lambda a, sg: 0.0 if ("XYZ" if sg > 0 else "xyz")[a] in skip else b          # at a side that is left out nothing is rounded: the others reach all the way, or a slit stays open
        for key, (a, sg) in AX.items():
            if key in skip: continue
            u, v = (a + 1) % 3, (a + 2) % 3; val = hi[a] if sg > 0 else lo[a]; q = np.zeros((4, 3)); q[:, a] = val
            uu = (lo[u] + B(u, -1), hi[u] - B(u, 1), hi[u] - B(u, 1), lo[u] + B(u, -1)); vv = (lo[v] + B(v, -1), lo[v] + B(v, -1), hi[v] - B(v, 1), hi[v] - B(v, 1)); q[:, u] = uu; q[:, v] = vv; q = q if sg > 0 else q[::-1]; put(q, key, mats.get(key, mat)); n = np.zeros(3); n[a] = sg; ax[key] = n
        if b > 0:
            for a in range(3):                              # 12 edges
                u, v = (a + 1) % 3, (a + 2) % 3
                for su in (-1, 1):
                    for sv in (-1, 1):
                        ku, kv = ("XYZ" if su > 0 else "xyz")[u], ("XYZ" if sv > 0 else "xyz")[v]
                        if ku in skip or kv in skip: continue
                        q = np.zeros((4, 3)); U_ = hi[u] if su > 0 else lo[u]; V_ = hi[v] if sv > 0 else lo[v]; q[0] = q[1] = 0; q[:, a] = (lo[a] + B(a, -1), hi[a] - B(a, 1), hi[a] - B(a, 1), lo[a] + B(a, -1))
                        q[:2, u] = U_; q[:2, v] = V_ - sv * b; q[2:, u] = U_ - su * b; q[2:, v] = V_; nn = np.stack([ax[ku], ax[ku], ax[kv], ax[kv]])
                        if su * sv > 0: q, nn = q[::-1], nn[::-1]
                        put(q, ku, mats.get(ku, mat), nn)
            for sx in (-1, 1):                              # 8 corners
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        k3 = ("X" if sx > 0 else "x", "Y" if sy > 0 else "y", "Z" if sz > 0 else "z")
                        if any(k in skip for k in k3): continue
                        c = np.array([hi[0] if sx > 0 else lo[0], hi[1] if sy > 0 else lo[1], hi[2] if sz > 0 else lo[2]]); q = np.array([c - (0, sy * b, sz * b), c - (sx * b, 0, sz * b), c - (sx * b, sy * b, 0)]); nn = np.stack([ax[k] for k in k3])
                        if sx * sy * sz < 0: q, nn = q[::-1], nn[::-1]
                        put(q, k3[0], mats.get(k3[0], mat), nn)
        for (m, k), (P, U, N, ch) in by.items(): s.faces(np.stack(P), m, np.stack(U), np.stack(N), C, ch)
    def bar(s, p0, p1, w, h, mat, up=(0, 1, 0), ends=False, C=None, off=(0, 0)):
        """Straight rectangular bar from p0 to p1: w across (level), h along up."""
        p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L; a, b = frame(d, up)
        with s.at(*p0, R=np.stack([a, b, -d], 1)): s.box(off[0] - w / 2, off[0] + w / 2, off[1] - h / 2, off[1] + h / 2, -L, 0, mat, skip="" if ends else "Zz", C=C)
    def tube(s, p0, p1, r, mat, n=8, r1=None, caps="", C=None, smooth=True, turn=0.0, uvs=1.0):
        """Round bar. caps: "0", "1" or "01" closes the ends."""
        p0, p1 = np.array(p0, float), np.array(p1, float); r1 = r if r1 is None else r1; d = p1 - p0; L = np.linalg.norm(d); d = d / L; a, b = frame(d); t = np.arange(n + 1) * math.tau / n + turn; k = per_m(mat) * uvs
        dirs = np.cos(t)[:, None] * a + np.sin(t)[:, None] * b; A, B = p0 + dirs * r, p1 + dirs * r1; sl = (r - r1) / L; nr = dirs + d * sl; nr /= np.linalg.norm(nr, axis=1, keepdims=True); i = np.arange(n); j = i + 1; arc = t * max(r, r1) * k
        P = np.stack([A[i], A[j], B[j], B[i]], 1)[:, ::-1]; U = np.stack([np.stack([arc[i], 0 * arc[i]], 1), np.stack([arc[j], 0 * arc[i]], 1), np.stack([arc[j], 0 * arc[i] + L * k], 1), np.stack([arc[i], 0 * arc[i] + L * k], 1)], 1)[:, ::-1]
        U = U * np.array([-1, 1]); N = np.stack([nr[i], nr[j], nr[j], nr[i]], 1)[:, ::-1] if smooth else None; s.grp += 1; g = s.grp; mid = dirs[i] + dirs[j]; big = np.abs(np.stack([a, b])).max(0); axis = [(g, "h0") if m @ a + 1e-6 >= 0 else (g, "h1") for m in mid]; va, vb = unit(a), unit(-a)
        ch = [(k_, va if k_[1] == "h0" else vb) for k_ in axis] if s.lm and not s.flat else None
        s.faces(P, mat, U, N, C, ch)
        for c in caps:
            q, dd, rr = (A, -d, r) if c == "0" else (B, d, r1); o = p0 if c == "0" else p1; T = np.stack([np.broadcast_to(o, (n, 3)), q[i], q[j]], 1); T = T[:, ::-1] if c == "1" else T
            Uc = np.stack([(T - o) @ a * (-1 if c == "1" else 1), (T - o) @ b], 2) * k; s.faces(T, mat, Uc, None, C, [((g, c), dd)] * n if s.lm and not s.flat else None)
    def pipe(s, pts, r, mat, n=8, C=None, caps=""):
        """Tube along a polyline with mitred bends."""
        pts = [np.array(p, float) for p in pts]; k = per_m(mat); d = [unit(b - a) for a, b in zip(pts, pts[1:])]; a, b = frame(d[0]); t = np.arange(n + 1) * math.tau / n; ring = pts[0] + (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b) * r; dirs = np.cos(t)[:, None] * a + np.sin(t)[:, None] * b; at = 0.0; i = np.arange(n); j = i + 1; arc = t * r * k; s.grp += 1; g = s.grp
        for m in range(len(d)):
            L = np.linalg.norm(pts[m + 1] - pts[m]); nn = unit(d[m] + d[m + 1]) if m + 1 < len(d) else d[m]; h = ((pts[m + 1] - ring) @ nn) / (d[m] @ nn); nxt = ring + h[:, None] * d[m]; P = np.stack([ring[i], ring[j], nxt[j], nxt[i]], 1)[:, ::-1]
            U = np.stack([np.stack([arc[i], 0 * i + at], 1), np.stack([arc[j], 0 * i + at], 1), np.stack([arc[j], 0 * i + at + L * k], 1), np.stack([arc[i], 0 * i + at + L * k], 1)], 1)[:, ::-1] * np.array([-1, 1]); N = np.stack([dirs[i], dirs[j], dirs[j], dirs[i]], 1)[:, ::-1]
            aa, _ = frame(d[m]); s.faces(P, mat, U, N, C, [((g, m, bool(x @ aa >= 0)), aa if x @ aa >= 0 else -aa) for x in (dirs[i] + dirs[j])] if s.lm and not s.flat else None); at += L * k
            if m + 1 < len(d): v = np.cross(d[m], d[m + 1]); c = d[m] @ d[m + 1]; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Rm = np.eye(3) + K + K @ K / (1 + c) if c > -.99 else np.eye(3); dirs = dirs @ Rm.T
            ring = nxt
        if "1" in caps: s.faces(np.stack([np.broadcast_to(pts[-1], (n, 3)), ring[j], ring[i]], 1)[:, ::-1], mat, None, None, C)
    def sweep(s, prof, p0, p1, mat, up=(0, 1, 0), smooth=False, caps=False, C=None, closed=False):
        """Sweeps an open 2D outline (list of (across, up), left to right as seen when looking from p0 to p1 with the visible side on the right... order counter-clockwise from outside) along a line."""
        p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L; a, b = frame(d, up); q = np.array(prof, float); q = np.concatenate([q, q[:1]]) if closed else q; k = per_m(mat); w = p0 + q[:, :1] * a + q[:, 1:] * b; seg = np.linalg.norm(np.diff(q, axis=0), axis=1); at = np.concatenate([[0], np.cumsum(seg)]) * k
        i = np.arange(len(q) - 1); j = i + 1; P = np.stack([w[i], w[j], w[j] + d * L, w[i] + d * L], 1)[:, ::-1]; U = np.stack([np.stack([at[i], 0 * at[i]], 1), np.stack([at[j], 0 * at[i]], 1), np.stack([at[j], 0 * at[i] + L * k], 1), np.stack([at[i], 0 * at[i] + L * k], 1)], 1)[:, ::-1] * np.array([-1, 1]); s.faces(P, mat, U, None, C)
        if caps:
            v = w if closed else np.concatenate([w, w[:1]]); i = np.arange(len(v) - 1); j = i + 1          # an open outline closes along its foot
            for o, sg in ((np.zeros(3), 1), (d * L, -1)): c = w.mean(0); T = np.stack([np.broadcast_to(c, (len(i), 3)), v[i], v[j]], 1) + o; s.faces(T if sg > 0 else T[:, ::-1], mat, None, None, C)
    def grid(s, xs, zs, y, mat, C=None, up=True, uvs=1.0):
        """Level sheet with vertices at xs x zs. y: number or f(X, Z). C: f(X, Z) -> (ao, dirt, wet) arrays, sampled at the vertices."""
        X, Z = np.meshgrid(np.asarray(xs, float), np.asarray(zs, float)); Y = y(X, Z) if callable(y) else np.full(X.shape, float(y)); V = np.stack([X, Y, Z], 2); c = np.stack([np.broadcast_to(q, X.shape) for q in (C(X, Z) if callable(C) else (C or (1, s.dirt, 0)))], 2)
        f = lambda A: np.stack([A[1:, :-1], A[1:, 1:], A[:-1, 1:], A[:-1, :-1]], 2).reshape(-1, 4, A.shape[2]); P, Q = f(V), f(c)
        if not up: P, Q = P[:, ::-1], Q[:, ::-1]
        s.grp += 1; s.faces(P, mat, None, None, Q, [((s.grp, "g"), "Y" if up else "y")] * len(P), uvs)
    def lathe(s, prof, mat, n=16, C=None):
        """Turned part around the local Y axis. prof: (radius, height) from bottom to top. A level step outward faces down, a level step inward faces up."""
        for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
            if abs(y1 - y0) < 1e-6:
                t = np.arange(n + 1) * math.tau / n; a = np.stack([np.cos(t) * r0, 0 * t + y0, np.sin(t) * r0], 1); b = np.stack([np.cos(t) * r1, 0 * t + y1, np.sin(t) * r1], 1); i = np.arange(n); P = np.stack([a[i], b[i], b[i + 1], a[i + 1]], 1)
                s.faces(P, mat, None, None, C)
            else: s.tube((0, y0, 0), (0, y1, 0), max(r0, 1e-4), mat, n, max(r1, 1e-4), C=C)
    def sphere(s, r, mat, n=12, C=None):
        """Smooth ball around the local origin, n sides, n / 2 rings."""
        h = max(3, n // 2); th = np.linspace(0, math.pi, h + 1); ph = np.arange(n + 1) * math.tau / n; k = per_m(mat); D3 = lambda t, p: np.stack([np.sin(t) * np.cos(p), -np.cos(t), np.sin(t) * np.sin(p)], -1); T, F = np.meshgrid(th, ph, indexing="ij"); V = D3(T, F); U = np.stack([-F * r * k, T * r * k], 2)
        q = lambda A: np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 4, A.shape[2]); P, N, Q = q(V), q(V), q(U); mid = [slice(n, (h - 1) * n)]; s.faces(P[mid[0]] * r, mat, Q[mid[0]], N[mid[0]], C)
        s.faces(P[:n][:, [0, 1, 2]] * r, mat, Q[:n][:, [0, 1, 2]], N[:n][:, [0, 1, 2]], C); s.faces(P[-n:][:, [0, 1, 3]] * r, mat, Q[-n:][:, [0, 1, 3]], N[-n:][:, [0, 1, 3]], C)
    def plate(s, contours, depth, mat, side=None, bevel=0.0, k=1.0, back=False, tris=None):
        """Upright cut-out shape (letters, logos): contours in meters, x to the right and y up as the viewer sees it, looking at the face from +Z. The back sits at z = 0, the face at z = depth."""
        P2, T = tris if tris is not None else triangulate(contours); m2 = side or mat; f = np.concatenate([P2, np.full((len(P2), 1), depth)], 1); s.grp += 1; g = s.grp; s.faces(f[T], mat, None, None, None, [((g, "Z"), "Z")] * len(T))
        if back: b = f.copy(); b[:, 2] = 0; s.faces(b[T][:, ::-1], m2, None, None, None, [((g, "z"), "z")] * len(T))
        for c in contours:
            c = np.asarray(c, float); a, b = c, np.roll(c, -1, 0); z0, z1 = np.zeros((len(c), 1)), np.full((len(c), 1), depth); s.faces(np.stack([np.concatenate([a, z0], 1), np.concatenate([b, z0], 1), np.concatenate([b, z1], 1), np.concatenate([a, z1], 1)], 1), m2, None, None, None, [((g, "s"), "Z")] * len(c))
    def sign(s, name, x, y, z, w=None, h=None, mat="sign", depth=0.0, side="metal_dark", crop=None, C=None, back=False):
        """Printed panel from the sign atlas, facing local +Z, centered on x, y, front at z."""
        import atlas_uv as au
        if mat == "sign" and name in au.SIGN["_cutout"]: mat = "sign_mask"                # painted numbers, torn paper: the opaque material would show a plain plate
        u0, v0, u1, v1 = au.sign(name); W, H = au.sign_size(name); w = w or (h / H * W if h else W); h = h or w / W * H
        if crop: a, b, c, d = crop; u0, u1, v0, v1 = u0 + (u1 - u0) * a, u0 + (u1 - u0) * b, v0 + (v1 - v0) * c, v0 + (v1 - v0) * d
        x0, x1, y0, y1 = x - w / 2, x + w / 2, y - h / 2, y + h / 2; s.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], C=C)
        if back: s.quad((x1, y0, z - depth), (x0, y0, z - depth), (x0, y1, z - depth), (x1, y1, z - depth), mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], C=C)
        if depth and mat != "sign_mask": s.box(x0, x1, y0, y1, z - depth, z, side, skip="Z" + ("z" if back else ""))      # behind a cut-out one a board would only darken the wall that shows through
    def socket(s, name, x, y, z): s.sock.append((name, s.T + s.R @ np.array([x, y, z], float)))
    def use(s, o, x=0, y=0, z=0, yaw=0):
        """Copies the parts of another mesh into this one (lightmap rectangles become own ones)."""
        R = rot_yaw(math.radians(yaw)); s.grp += 1; g = s.grp; inv = {c["i"]: k for k, c in o.charts.items()}
        for b in o.B:
            W = b["P"] @ R.T + (x, y, z); W = W @ s.R.T + s.T; idx = np.zeros(len(W), int)
            if s.lm:
                for j, ci in enumerate(b["ch"]):
                    key = (g, inv[ci])
                    if key not in s.charts: c = o.charts[inv[ci]]; s.charts[key] = dict(i=len(s.charts), u=s.R @ (R @ c["u"]), v=s.R @ (R @ c["v"]), lo=np.full(2, 1e9), hi=np.full(2, -1e9))
                    c = s.charts[key]; q = np.stack([W[j] @ c["u"], W[j] @ c["v"]], 1); c["lo"] = np.minimum(c["lo"], q.min(0)); c["hi"] = np.maximum(c["hi"], q.max(0)); idx[j] = c["i"]
            s.B.append(dict(P=W, U=b["U"], N=b["N"] @ R.T @ s.R.T, C=b["C"], mat=b["mat"], only=b["only"] if s.only is None else s.only, ch=idx))
    # ---- output
    def adopt(s):
        """Joints and painted lines (narrower than 4.5 cm, at most 6 mm in front of a bigger surface) share the light of that surface. A rectangle of their own would be thinner than one texel and could catch light from the other side of the wall."""
        ch = sorted(s.charts.values(), key=lambda c: c["i"]); size = [c["hi"] - c["lo"] for c in ch]; thin = [c["i"] for c, d in zip(ch, size) if d.min() < .045 and d.max() > .3]; F = {}; to = {}
        if not thin: return 0
        for b in s.B:
            for P, c in zip(b["P"], b["ch"]): a = ch[c]; F.setdefault(int(c), []).append((np.stack([P @ a["u"], P @ a["v"]], 1), P @ np.cross(a["u"], a["v"])))
        for t in thin:
            a = ch[t]; d = np.concatenate([q[1] for q in F[t]]); k = int(size[t].argmax()); p = np.repeat((a["lo"] + a["hi"])[None] / 2, 9, 0); p[:, k] = np.linspace(a["lo"][k] + .02 * size[t][k], a["hi"][k] - .02 * size[t][k], 9)
            if np.ptp(d) > .004: continue
            for h in ch:
                if h["i"] in thin or h["u"] @ a["u"] < .9999 or h["v"] @ a["v"] < .9999: continue
                q = np.clip(p, h["lo"] + .001, h["hi"] - .001); hit = np.zeros(9, bool)
                if np.abs(q - p).max() > .03: continue
                for c, e in F[h["i"]]:
                    if -.0005 < d.mean() - e.mean() < .006 and np.ptp(e) < .001: r = np.roll(c, -1, 0) - c; w = q[:, None] - c; x = r[:, 0] * w[:, :, 1] - r[:, 1] * w[:, :, 0]; hit |= (x >= -1e-6).all(1) | (x <= 1e-6).all(1)
                if hit.sum() >= 8: to[t] = h["i"]; break
        new = np.zeros(len(ch), int); keep = [c for c in ch if c["i"] not in to]
        for n, c in enumerate(keep): new[c["i"]] = n
        for t, h in to.items(): new[t] = new[h]
        for n, c in enumerate(keep): c["i"] = n
        for b in s.B: b["ch"] = new[b["ch"]]
        s.charts = {n: c for n, c in enumerate(keep)}; return len(to)
    def save(s, origin=(0, 0, 0)):
        """Writes data/mesh/<name>.bfm with the given world point as its origin. Returns the triangle count of level 0."""
        s.adopted = s.adopt() if s.lm else 0; o = np.array(origin, float); ch = sorted(s.charts.values(), key=lambda c: c["i"]); side = 1.0; area_used = 0.0
        if s.lm:
            wh = np.array([np.maximum(c["hi"] - c["lo"], .02) for c in ch]); side, pos, turn = pack(wh, s.pad); area_used = float((wh[:, 0] * wh[:, 1]).sum()); cu = np.stack([c["u"] for c in ch]); cv = np.stack([c["v"] for c in ch]); clo = np.stack([c["lo"] for c in ch])
        V = []; T = []; S = []; L = []; nv = 0; ni = 0; area = 0.0
        for k in range(len(s.lods)):
            bs = [b for b in s.B if b["only"] is None or k in b["only"]]; mats = []; [mats.append(b["mat"]) for b in bs if b["mat"] not in mats]; first = len(S)
            for m in mats:
                cnt = 0
                for b in bs:
                    if b["mat"] != m: continue
                    P, U, N, C, c = b["P"], b["U"], b["N"], b["C"], b["ch"]; n, q = P.shape[:2]
                    if s.lm:
                        a = np.stack([np.einsum("nkd,nd->nk", P, cu[c]), np.einsum("nkd,nd->nk", P, cv[c])], 2) - clo[c][:, None]; t = turn[c]; a = np.clip(a, 0, wh[c][:, None]); a[t] = np.stack([wh[c[t], 1][:, None] - a[t][:, :, 1], a[t][:, :, 0]], 2); L1 = (a + pos[c][:, None]) / side
                    else: L1 = np.zeros((n, q, 2))
                    tri = [(0, 1, 2), (0, 2, 3)] if q == 4 else [(0, 1, 2)]
                    for t in tri:
                        p, u, nn, cc, l1 = (x[:, list(t)] for x in (P, U, N, C, L1)); e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; d1, d2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; bad = np.abs(det) < 1e-14; det = np.where(bad, 1, det)
                        tg = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; bt = (e2 * d1[:, :1] - e1 * d2[:, :1]) / det[:, None]; fn = np.cross(e1, e2); tg[bad] = np.cross((0, 1, 0), fn[bad]) + (1e-9, 0, 0)
                        area += float(np.linalg.norm(fn, axis=1).sum()) / 2 if k == 0 else 0
                        tg = tg[:, None] - nn * np.einsum("nkd,nd->nk", nn, tg)[:, :, None]; tg /= np.maximum(np.linalg.norm(tg, axis=2, keepdims=True), 1e-12); sg = np.einsum("nkd,nd->nk", np.cross(nn, tg), bt) >= 0
                        good = np.linalg.norm(fn, axis=1) > 2e-9; V.append(np.concatenate([p - o, nn, tg, u, l1, cc, sg[:, :, None]], 2)[good].reshape(-1, 17)); cnt += int(good.sum())
                S.append((ni, cnt * 3, m)); ni += cnt * 3
            L.append((first, len(S) - first, s.lods[k]))
        A = np.concatenate(V); rec = np.zeros(len(A), [("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2), ("c", "u1", 4)])
        rec["p"] = np.round(A[:, :3], 5); rec["n"] = oct16(A[:, 3:6]); rec["t"] = oct16(np.round(A[:, 6:9], 3)); rec["u0"] = np.round(np.stack([A[:, 9], 1 - A[:, 10]], 1), 5); rec["u1"] = np.round(np.clip(A[:, 11:13], 0, 1) * 65535); rec["c"] = np.round(np.clip(np.stack([A[:, 13], A[:, 14], A[:, 15], A[:, 16]], 1), 0, 1) * 255)
        un, inv = np.unique(rec, return_inverse=True); order = np.full(len(un), -1); fi = np.unique(inv, return_index=True)[1]; rank = np.argsort(np.argsort(fi)); un = un[np.argsort(fi)]; I = rank[inv].astype("<u4")            # vertices in the order they are first used
        lo, hi = un["p"].min(0), un["p"].max(0); fill = area_used / side ** 2 if s.lm else 0.0; ar = area_used if s.lm else area         # side of the lightmap square in meters = sqrt(area / fill)
        out = struct.pack("<7I", MESH_MAGIC, (2 if s.lm else 0) | 8, len(un), len(I), len(L), len(S), len(s.sock)) + struct.pack("<8f", *lo, *hi, ar, max(fill, 1e-3)) + b"\0" * 32
        out += b"".join(struct.pack("<IIf", *l) for l in L) + b"".join(struct.pack("<II48s", a, c, m.encode()) for a, c, m in S) + b"".join(struct.pack("<32si3f4f", n.encode(), -1, *(p - o), 0, 0, 0, 1) for n, p in s.sock)
        vb = np.zeros(len(un), [("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)]); [vb.__setitem__(f, un[f]) for f in vb.dtype.names]; out += vb.tobytes() + un["c"].tobytes() + I.tobytes()
        os.makedirs(MESH_DIR, exist_ok=True); p = os.path.join(MESH_DIR, s.name + ".bfm"); tmp = p + f".{os.getpid()}.tmp"; open(tmp, "wb").write(out); os.replace(tmp, p); s.info = dict(tris=[sum(q[1] for q in S[a:a + n]) // 3 for a, n, _ in L], verts=len(un), side=side, fill=fill, mats=sorted({q[2] for q in S}), lo=lo, hi=hi); return s.info["tris"][0]

def pack(wh, pad):
    """Packs rectangles (meters) into the smallest square, skyline style, quarter turns allowed. Returns side, positions of the lower left corners, turned flags."""
    n = len(wh); W = wh + pad; big = np.maximum(W[:, 0], W[:, 1]); order = np.argsort(-big - np.minimum(W[:, 0], W[:, 1]) * .01); side = max(math.sqrt(float((W[:, 0] * W[:, 1]).sum())) * 1.01, float(big.max()))
    while True:
        pos = np.zeros((n, 2)); turn = np.zeros(n, bool); sky = [(0.0, 0.0, side)]; ok = True                       # x, y, width
        for i in order:
            best = None
            for t in (False, True):
                w, h = (W[i, 1], W[i, 0]) if t else (W[i, 0], W[i, 1])
                for a in range(len(sky)):
                    x = sky[a][0]
                    if x + w > side + 1e-9: break
                    y = 0.0; left = w; b = a
                    while left > 1e-9: y = max(y, sky[b][1]); left -= sky[b][2] if b > a else sky[b][2]; b += 1
                    if y + h <= side + 1e-9 and (best is None or (y + h, x) < best[0]): best = ((y + h, x), x, y, w, h, t)
                if abs(W[i, 0] - W[i, 1]) < 1e-6: break
            if best is None: ok = False; break
            _, x, y, w, h, t = best; pos[i] = (x + pad / 2, y + pad / 2); turn[i] = t; new = []
            for sx, sy, sw in sky:
                if sx + sw <= x + 1e-9 or sx >= x + w - 1e-9: new.append((sx, sy, sw)); continue
                if sx < x - 1e-9: new.append((sx, sy, x - sx))
                if sx + sw > x + w + 1e-9: new.append((x + w, sy, sx + sw - x - w))
            new.append((x, y + h, w)); new.sort(); sky = []
            for q in new:
                if sky and abs(sky[-1][1] - q[1]) < 1e-9: sky[-1] = (sky[-1][0], sky[-1][1], sky[-1][2] + q[2])
                else: sky.append(q)
        if ok: return side, pos, turn
        side *= 1.03

def triangulate(contours):
    """Ear clipping for outlines with holes. Outer contours counter-clockwise, holes clockwise (y up). Returns points, triangles."""
    cs = [np.asarray(c, float) for c in contours]; ar = lambda p: float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) / 2); off = np.cumsum([0] + [len(c) for c in cs]); pts = np.concatenate(cs); T = []
    def inside(p, poly): x, y = p; a, b = poly, np.roll(poly, -1, 0); c = (a[:, 1] > y) != (b[:, 1] > y); xs = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(np.abs(b[:, 1] - a[:, 1]) < 1e-15, 1e-15, b[:, 1] - a[:, 1]); return bool((c & (x < xs)).sum() & 1)
    outer = [i for i, c in enumerate(cs) if ar(c) > 0]; holes = [i for i, c in enumerate(cs) if ar(c) <= 0]
    for o in outer:
        loop = list(range(off[o], off[o + 1])); mine = [h for h in holes if inside(cs[h][0], cs[o]) and not any(q != o and ar(cs[q]) < ar(cs[o]) and inside(cs[h][0], cs[q]) for q in outer)]
        for h in sorted(mine, key=lambda h: -cs[h][:, 0].max()):                                                       # join every hole with a bridge to a corner it can see
            hl = list(range(off[h], off[h + 1])); k = max(range(len(hl)), key=lambda i: pts[hl[i]][0]); p = pts[hl[k]]; A = pts[loop]; B = pts[loop[1:] + loop[:1]]; best = None
            for i in np.argsort(((A - p) ** 2).sum(1)):
                q = A[i]; d = q - p; c1 = (B[:, 0] - A[:, 0]) * (p[1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (p[0] - A[:, 0]); c2 = (B[:, 0] - A[:, 0]) * (q[1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (q[0] - A[:, 0]); c3 = d[0] * (A[:, 1] - p[1]) - d[1] * (A[:, 0] - p[0]); c4 = d[0] * (B[:, 1] - p[1]) - d[1] * (B[:, 0] - p[0])
                if not ((c1 * c2 < -1e-15) & (c3 * c4 < -1e-15)).any(): best = i; break
            loop = loop[:best + 1] + hl[k:] + hl[:k + 1] + loop[best:]
        n = len(loop); idx = list(loop); guard = 0; i = 0
        while len(idx) > 3 and guard < len(idx) * 2 + 10:
            m = len(idx); a, b, c = pts[idx[i - 1]], pts[idx[i % m]], pts[idx[(i + 1) % m]]; cr = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); ear = cr > 1e-14
            if ear:
                q = pts[[j for j in idx if j not in (idx[i - 1], idx[i % m], idx[(i + 1) % m])]]
                if len(q): s1 = (b[0] - a[0]) * (q[:, 1] - a[1]) - (b[1] - a[1]) * (q[:, 0] - a[0]); s2 = (c[0] - b[0]) * (q[:, 1] - b[1]) - (c[1] - b[1]) * (q[:, 0] - b[0]); s3 = (a[0] - c[0]) * (q[:, 1] - c[1]) - (a[1] - c[1]) * (q[:, 0] - c[0]); near = (np.abs(q - a).max(1) < 1e-9) | (np.abs(q - b).max(1) < 1e-9) | (np.abs(q - c).max(1) < 1e-9); ear = not ((s1 >= 0) & (s2 >= 0) & (s3 >= 0) & ~near).any()
            if ear or abs(cr) < 1e-14:
                if ear: T.append((idx[i - 1], idx[i % m], idx[(i + 1) % m]))
                idx.pop(i % m); guard = 0; i = i % max(len(idx), 1)
            else: i = (i + 1) % m; guard += 1
        if len(idx) == 3: T.append(tuple(idx))
    return pts, np.array(T, int)
