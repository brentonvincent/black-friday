"""gear_b's workshop, Blender side: armor, pads and packs modelled by script around the base person, in millimetres of person space (+X his right, +Y front, +Z up, bind pose).

It stands on the weapon toolkit (art/weapons/common.py: prism, loft, sweep, cut, bevel ... and the Gun class with its UV packing) and adds:
  Tube      a smooth tube fitted to the measured clothes of a body part (torso, thigh, shin, upper arm, forearm, neck, head); points on it are addressed by (t, s):
            t = millimetres along the part, s = millimetres around it from its middle line
  bend      lays a flat design (outline, holes, bevels) on a Tube or plane; shell = hard panel, pad = quilted soft panel, band / ribbon = webbing
  Sheet     many parts in ONE texture sheet. The painter works at 1:K, so that wear, scratches and edge rounding made for guns have the right size on armor.
Every panel remembers its flat design (outline and flat coordinates), from which paint.py makes seams, stitches, piping, webbing and quilting.
Left parts are never modelled: gear_b_looks.py mirrors the right ones (same texture area)."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); os.environ.setdefault("BF_ROLE", "gear_b")
for _p in (os.path.join(ROOT, "art", "weapons"), os.path.join(ROOT, "art", "lib"), os.path.join(HERE, "..")):
    if _p not in sys.path: sys.path.insert(0, _p)
sys.dont_write_bytecode = True
import bpy, bmesh
from mathutils import Matrix, Vector
import common as C
from common import fillet, rrect, stadium, ngon, arc, curve2, mirror2, prism, box, box2, cyl, tube, lathe, loft, superloop, sweep, hexbar, helix, cut, join, move, rot, dup, mirror, place, delete, xform, bolt
import base_rig as R
K = 2.5                                                                # real millimetres per painter millimetre
SRC = os.path.join(HERE, "src"); unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)
MM = lambda p: np.asarray(p, float) * 1000


# ------------------------------------------------------------------------------------------------ smooth tubes around the body
_B = {}
def cloth(*parts):
    import gear_common as G
    if parts not in _B: _B[parts] = G.body(parts)
    return _B[parts]


class Tube:
    """a, b: axis from a to b in mm (t = 0 at a). front: direction of the middle line s = 0. Radii are measured with rays on the clothes and smoothed (k harmonics around, sm mm along)."""
    def __init__(s, a, b, front, parts, t0, t1, k=4, sm=28., fix=None, nt=36, nth=72, grow=0.):
        s.a, s.b = np.array(a, float), np.array(b, float); s.ax = unit(s.b - s.a); f = np.array(front, float); s.f = unit(f - s.ax * (f @ s.ax)); s.r = np.cross(s.f, s.ax)      # r = to the right of the front, seen from outside with the axis up
        s.T = np.linspace(t0, t1, nt); s.TH = np.linspace(-np.pi, np.pi, nth, endpoint=False)
        import hashlib; src = os.path.join(HERE, "..", "base_src", "frames.npz"); cdir = os.path.join(ROOT, "build", "scratch", "gear_b", "tubes"); key = hashlib.md5(repr((np.round(s.a, 3).tolist(), np.round(s.b, 3).tolist(), np.round(s.f, 4).tolist(), parts, t0, t1, nt, nth, os.path.getmtime(src) if os.path.exists(src) else 0)).encode()).hexdigest()[:16]; cf = f"{cdir}/{key}.npy"
        if os.path.exists(cf): RR = np.load(cf)                             # measured before: the clothes have not changed since
        else:
            B = cloth(*parts); RR = np.full((nt, nth), np.nan)
            for i, t in enumerate(s.T):
                for j, th in enumerate(s.TH):
                    o = s.a + s.ax * t; d = s.f * math.cos(th) + s.r * math.sin(th); h, _, l = B.ray(o * .001, d, .45)
                    if h is not None: RR[i, j] = l * 1000
            os.makedirs(cdir, exist_ok=True); np.save(cf, RR)
        if fix: RR = fix(s.T, s.TH, RR)
        col = np.nanmedian(RR, 1); RR = np.where(np.isnan(RR), col[:, None], RR); F = np.fft.rfft(RR, axis=1); w = np.ones(F.shape[1]); w[k + 1:] = 0; w[k] = .5; S = np.fft.irfft(F * w, nth, axis=1)
        dt = s.T[1] - s.T[0]; g = np.exp(-.5 * (np.arange(-14, 15) * dt / sm) ** 2); g /= g.sum(); P = np.concatenate([np.repeat(S[:1], 14, 0), S, np.repeat(S[-1:], 14, 0)]); s.RR = np.stack([np.convolve(P[:, j], g, "valid") for j in range(nth)], 1) + grow; s.mean = s.RR.mean(1)
        s.peak = float(np.nanpercentile(RR - s.RR, 97))

    def rad(s, t, th):
        t, th = np.broadcast_arrays(np.asarray(t, float), np.asarray(th, float)); n = len(s.TH); y = np.clip((t - s.T[0]) / (s.T[1] - s.T[0]), 0, len(s.T) - 1.0001); i = y.astype(int); a = y - i; x = ((th + np.pi) / (2 * np.pi) * n) % n; j = x.astype(int) % n; b = x - np.floor(x); j2 = (j + 1) % n
        return (s.RR[i, j] * (1 - b) + s.RR[i, j2] * b) * (1 - a) + (s.RR[i + 1, j] * (1 - b) + s.RR[i + 1, j2] * b) * a

    def at(s, t, th, off=0.):
        """Point at height t and angle th (radians), off mm above the smoothed clothes."""
        t, th = np.broadcast_arrays(np.asarray(t, float), np.asarray(th, float)); r = s.rad(t, th) + off; return s.a + s.ax * t[..., None] + (s.f * np.cos(th)[..., None] + s.r * np.sin(th)[..., None]) * r[..., None]

    def _arc(s, t):
        """Angle and way around for one height."""
        th = np.linspace(-np.pi, np.pi, 181); P = s.at(np.full(181, float(t)), th); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return th, l - np.interp(0, th, l)

    def ang(s, t, sm):
        """Angle for sm mm around at height t (scalars or equal arrays)."""
        t, sm = np.broadcast_arrays(np.asarray(t, float), np.asarray(sm, float)); out = np.empty(t.shape); q = np.round(t.reshape(-1), 1); f = sm.reshape(-1); o = out.reshape(-1)
        for u in np.unique(q): th, l = s._arc(u); k = q == u; o[k] = np.interp(f[k], l, th)
        return o.reshape(t.shape)

    def p(s, t, sm, off=0.): return s.at(t, s.ang(t, sm), off)

    def nrm(s, t, sm, d=3.):
        a = s.p(np.asarray(t, float) + d, sm) - s.p(np.asarray(t, float) - d, sm); b = s.p(t, np.asarray(sm, float) + d) - s.p(t, np.asarray(sm, float) - d); n = np.cross(b, a); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12; c = s.p(t, sm) - (s.a + s.ax * np.asarray(t, float)[..., None]); return n * np.sign((n * c).sum(-1, keepdims=True))

    def ts(s, P):
        """Back from points to (t, s mm)."""
        P = np.asarray(P, float); q = P - s.a; t = q @ s.ax; th = np.arctan2(q @ s.r, q @ s.f); out = np.empty(len(P)); k = np.round(np.clip(t, s.T[0], s.T[-1]) / 4) * 4
        for u in np.unique(k): a, l = s._arc(u); m = k == u; out[m] = np.interp(th[m], a, l)
        return t, out


def _torso_fix(T, TH, RR):
    """The arms are in the way of the rays at the height of the chest: there the sides continue what is below them."""
    lim = np.where(np.abs(np.sin(TH)) > .80, 1, 0); ref = np.argmin(np.abs(T - 265))
    for i in range(len(T)):
        for j in range(len(TH)):
            if T[i] > 265 and lim[j]: RR[i, j] = RR[ref, j]
            elif T[i] > 265 and abs(math.sin(TH[j])) > .55 and RR[i, j] > 1.10 * RR[ref, j]: RR[i, j] = 1.04 * RR[ref, j]
    return RR


_T = {}
def torso():      # t = height above 1000 mm
    if "torso" not in _T: _T["torso"] = Tube((0, -20, 1000), (0, -30, 1500), (0, 1, 0), ("shirt", "trousers"), 0, 470, k=6, sm=34, fix=_torso_fix)
    return _T["torso"]
def back_torso():
    """The same trunk, seen from behind: s = 0 is the spine, positive towards his left."""
    if "back" not in _T: a = torso(); b = Tube.__new__(Tube); b.__dict__.update(a.__dict__); b.f, b.r = -a.f, -a.r; n = len(a.TH) // 2; b.RR = np.roll(a.RR, n, 1); _T["back"] = b
    return _T["back"]
def limb(name):
    """thigh, shin, upper, fore: right side. s = 0 looks forward for legs, outward-back for the arms (that is what one sees when he holds a gun)."""
    if name not in _T:
        H = {k: MM(v) for k, v in R.HEAD.items()}
        if name == "thigh": a, b = H["thigh_r"], H["calf_r"]; _T[name] = Tube(a, b, (0, 1, 0), ("trousers",), 70, 410, k=3, sm=40)
        if name == "shin": a, b = H["calf_r"], H["foot_r"]; _T[name] = Tube(a, b, (0, 1, 0), ("trousers", "boot"), 0, 400, k=3, sm=40)
        if name == "knee": a, b = H["calf_r"] + (0, 0, 110), H["calf_r"] - (0, 0, 130); _T[name] = Tube(a, b, (0, 1, 0), ("trousers",), 0, 240, k=3, sm=40)
        if name == "upper": a, b = H["upperarm_r"], H["forearm_r"]; _T[name] = Tube(a, b, (.7, .1, .7), ("shirt",), 40, 300, k=3, sm=34)
        if name == "fore": a, b = H["forearm_r"], H["hand_r"]; _T[name] = Tube(a, b, (.7, .1, .7), ("shirt", "glove"), 0, 250, k=3, sm=34)
        if name == "neck": _T[name] = Tube((0, -40, 1430), (0, -24, 1620), (0, 1, 0), ("hood", "shirt"), 0, 190, k=4, sm=16)
        if name == "seat": _T[name] = Tube((0, -20, 840), (0, -20, 1020), (0, -1, 0), ("shirt", "trousers"), 0, 180, k=6, sm=26)      # s = 0 is the middle of the back, positive towards his left
        if name == "head": _T[name] = Tube((0, -8, 1600), (0, -8, 1800), (0, 1, 0), ("hood",), 0, 170, k=5, sm=14)
    return _T[name]


def big(name, fat=1., extra=0.):
    """The same tube on the bulky body (bulk.py): name = torso, back or a limb."""
    key = f"{name}*{fat}+{extra}"
    if key not in _T:
        import bulk
        a = torso() if name == "torso" else back_torso() if name == "back" else limb(name); b = Tube.__new__(Tube); b.__dict__.update(a.__dict__); TT, HH = np.meshgrid(a.T, a.TH, indexing="ij")
        if name in ("back", "seat"): HH = HH + np.pi
        elif name in ("thigh", "shin", "knee"): HH = -HH                      # on the legs s counts towards the other leg
        b.RR = a.RR + bulk.grow("torso" if name in ("back", "seat") else name, TT - 160 * (name == "seat"), HH) * fat + extra; b.mean = b.RR.mean(1); _T[key] = b
    return _T[key]


def over(x, a0, a1, off=6., n=9, c=(-30., 1395.), parts=("shirt",), grow=0.):
    """Way over the shoulder in the plane x = const: angles from a0 (0 = front, 90 = up, 180 = back). Returns points and outward directions."""
    B = cloth(*parts); P, N = [], []
    for a in np.radians(np.linspace(a0, a1, n)):
        d = np.array((0, math.cos(a), math.sin(a))); h, _, l = B.ray(np.array((x, c[0], c[1])) * .001, d, .4); l = l * 1000 if l else 120.; P.append(np.array((x, c[0], c[1])) + d * (l + off + grow)); N.append(d)
    P = np.array(P); q = P.copy()
    for _ in range(3): q[1:-1] = q[1:-1] * .5 + (q[:-2] + q[2:]) * .25
    return q, np.array(N)


# ------------------------------------------------------------------------------------------------ flat design, then wrapped
# Everything that lies on the body is designed flat: x = way around (s), y = along (t), z = height above the clothes; with outlines, booleans and bevels like a sheet-metal
# part. bend() slices it and lays it on a Tube (or any other map). The flat place of every point stays known, so textures, seams and stitches follow the design exactly.
class Map:
    """to(F): flat (n, 3) -> space; back(P): the inverse."""
    def __init__(s, to, back, ax=None, period=None): s.to, s.back, s.ax, s.period = to, back, ax, period      # period = (first x, way all around) of a design that closes around a limb


def corners(fl, T, period=None):
    """Flat place of every triangle corner. Triangles that close a sleeve continue at its right end instead of jumping back to the left one."""
    q = fl[T].copy()
    if period:
        x0, L = period; q[..., 0] -= np.round((q[..., 0] - q[:, :1, 0]) / L) * L; low = q[..., 0].min(1) < x0 - .02 * L; q[low, :, 0] += L
    return q


def on_tube(T, off=0., turn=0., s0=0., t0=0.):
    """Flat (x, y, z) -> tube point at way s0 + x, height t0 + y, off + z above the clothes. turn = degrees the design is turned on the surface."""
    c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    def to(F): x, y = F[:, 0] * c - F[:, 1] * d + s0, F[:, 0] * d + F[:, 1] * c + t0; return T.p(y, x, F[:, 2] + off)
    def back(P):
        t, s = T.ts(P); q = P - T.a - T.ax * t[:, None]; h = np.linalg.norm(q, axis=1) - T.rad(t, np.arctan2(q @ T.r, q @ T.f)) - off; x, y = s - s0, t - t0; return np.stack([x * c + y * d, -x * d + y * c, h], 1)
    return Map(to, back, (T.a, T.ax))


def on_flare(T, ts, offs):
    """Like on_tube, but the height above the clothes changes along the part (gauntlets, flared cuffs)."""
    m = on_tube(T); o = lambda y: np.interp(y, ts, offs)
    def back(P): q = m.back(P); q[:, 2] -= o(q[:, 1]); return q
    return Map(lambda F: m.to(np.stack([F[:, 0], F[:, 1], F[:, 2] + o(F[:, 1])], 1)), back, m.ax)


def in_frame(at, out, up):
    """A flat piece on a plane: x to the right (seen from outside), y up, z out."""
    n = unit(out); u = np.array(up, float); u = unit(u - n * (u @ n)); r = np.cross(u, n); M = np.stack([r, u, n], 1); at = np.array(at, float); return Map(lambda F: F @ M.T + at, lambda P: (P - at) @ M)


def grid_lines(lo, hi, step): n = max(1, int(round((hi - lo) / step))); return [lo + (hi - lo) * k / n for k in range(1, n)]


def bend(ob, m, xs=None, ys=None, step=(24., 40.), puff=0., puff_r=30., outline=None, relief=None, open_back=True, floor=None):
    """Slices a flat solid along x and y (lists, or by step) and lays it on Map m. puff = soft bulge in mm, rising within puff_r from the outline; relief(x, y) = extra height for upper faces;
    open_back removes the underside. Returns the object; its flat map travels along for the painter."""
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); co = np.array([v.co for v in bm.verts]); lo, hi = co.min(0), co.max(0); xs = grid_lines(lo[0], hi[0], step[0]) if xs is None else xs; ys = grid_lines(lo[1], hi[1], step[1]) if ys is None else ys
    zlo = co[:, 2].min() if floor is None else floor
    if open_back: bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.9 and max(v.co.z for v in f.verts) < zlo + .02], context="FACES_ONLY")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for k, L in ((0, xs), (1, ys)):
        for q in L:
            c = [0, 0, 0]; c[k] = q; n = [0, 0, 0]; n[k] = 1; r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-3, plane_co=c, plane_no=n)
            for e in r["geom_cut"]:
                if isinstance(e, bmesh.types.BMEdge): e.seam = True
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.4), use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:], delimit={'SEAM'}); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.02)
    F = np.array([v.co for v in bm.verts]); ztop = F[:, 2].max()
    if puff or relief:
        up = np.clip((F[:, 2] - zlo) / max(ztop - zlo, 1e-6), 0, 1)
        if puff and outline is not None: d = np.maximum(poly_dist(F[:, :2], outline), 0); F[:, 2] += up * puff * (1 - np.exp(-(d / puff_r) * 1.6)) / (1 - math.exp(-1.6 * 1.6))
        if relief: F[:, 2] += up * np.array([relief(x, y) for x, y in F[:, :2]])
    P = m.to(F)
    for v, c in zip(bm.verts, P): v.co = c
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update(); mid = P.mean(0)
    # outward = the flat +z side
    s = 0.
    for f in bm.faces:
        c = np.array(f.calc_center_median()); q = m.back(c[None])[0]
        if abs(q[2] - ztop) < .35 * max(1., ztop - zlo) + 1: e = m.to((q + (0, 0, 1.))[None])[0] - c; s += np.sign(np.array(f.normal) @ e) * f.calc_area()
    if s == 0: s = sum(f.calc_area() * float(np.array(f.normal) @ (np.array(f.calc_center_median()) - mid)) for f in bm.faces); print(f"[kit] ATTENTION {ob.name}: the map gives no heights, outside found by volume")
    if s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); me.update(); FLAT[ob.name] = m
    if outline is not None: OUT[ob.name] = [tuple(map(float, p[:2])) for p in outline]
    if "wrap" in ob: del ob["wrap"]
    return ob


FLAT, OUT = {}, {}


def poly_dist(P, poly):
    """Distance of points to a closed outline, positive inside."""
    P = np.asarray(P, float); A = np.array([p[:2] for p in poly], float); Bq = np.roll(A, -1, 0); e = Bq - A; L = np.maximum((e * e).sum(1), 1e-9); q = P[:, None] - A[None]; t = np.clip((q * e).sum(2) / L, 0, 1); d = np.linalg.norm(q - e * t[..., None], axis=2).min(1); y, x = P[:, 1:2], P[:, :1]
    c = ((A[:, 1] > y) != (Bq[:, 1] > y)) & (x < (Bq[:, 0] - A[:, 0]) * (y - A[:, 1]) / np.where(Bq[:, 1] == A[:, 1], 1e-9, Bq[:, 1] - A[:, 1]) + A[:, 0]); return np.where(c.sum(1) % 2 == 1, d, -d)


def slab(outline, thick, base=0.): return prism([p[:2] for p in outline], base, base + thick, "Z")


def pad(outline, m, thick=8., puff=8., puff_r=34., bev=0., seg=1, step=(36., 44.), relief=None, base=0., arc_step=40.):
    """Soft quilted panel: outline (flat, with corner radii), thickness at the seam, bulge in the middle."""
    o = fillet(outline, arc_step); ob = slab(o, thick, base) if bev else tray(o, thick, base, .8)
    if bev: C.bevel(ob, bev, seg, 40, lambda c: c.z > base + thick * .5)
    return bend(ob, m, step=step, puff=puff, puff_r=puff_r, outline=o, relief=relief)


def tray(o, thick, base=0., slant=.62):
    """Flat solid with slanted sides, like a molded or pressed plate: the outline o is the foot, the top is slant * thick smaller all around."""
    P = np.array([p[:2] for p in o], float); d = slant * thick; n = len(P); a, b = np.roll(P, 1, 0), np.roll(P, -1, 0); e1 = P - a; e2 = b - P; e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-9; e2 /= np.linalg.norm(e2, axis=1, keepdims=True) + 1e-9; ar = np.sum(P[:, 0] * b[:, 1] - b[:, 0] * P[:, 1]); s = 1 if ar > 0 else -1; n1 = np.stack([-e1[:, 1], e1[:, 0]], 1) * s; n2 = np.stack([-e2[:, 1], e2[:, 0]], 1) * s; m = n1 + n2; m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; k = d / np.maximum((m * n1).sum(1), .35); Q = P + m * k[:, None]
    V = [(x, y, base) for x, y in P] + [(x, y, base + thick) for x, y in Q]; return C._ob(V, [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], "tray")


def shell(outline, m, thick=4., bev=0., seg=1, step=(36., 52.), holes=(), base=0., relief=None, xs=None, ys=None, open_back=True, arc_step=45., slant=.62):
    """Hard panel: outline (with corner radii), holes = closed profiles cut through, all flat. slant = molded sides; bev = sharp plate with a real bevel instead.
    Raised and sunk fields are painted: look=dict(fields=[(outline, height mm, softness mm), ...])."""
    o = fillet(outline, arc_step); ob = slab(o, thick, base) if bev else tray(o, thick, base, slant)
    for h in holes: cut(ob, slab(h, thick + 20, base - 10))
    if bev: C.bevel(ob, bev, seg, 28, lambda c: c.z > base + thick * .4)
    return bend(ob, m, xs=xs, ys=ys, step=step, outline=o, relief=relief, open_back=open_back)


def band(pts, m, w=25., thick=2.2, base=0., bev=.0, step=18., close=False):
    """Webbing or a flat bar along flat points."""
    P = np.array(pts, float); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); N = np.stack([-D[:, 1], D[:, 0]], 1) * w / 2; o = [tuple(q) for q in P + N] + [tuple(q) for q in (P - N)[::-1]]; ob = slab(o, thick, base)
    if bev: C.bevel(ob, bev, 1, 40)
    return bend(ob, m, step=(step, step), outline=o)


def ribbon(P, N, w, thick, name="strap", ends=True):
    """Flat band through space along points P with outward directions N."""
    P, N = np.asarray(P, float), np.asarray(N, float); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); S = np.cross(D, N); S /= np.linalg.norm(S, axis=1, keepdims=True); N = np.cross(S, D); wd = np.broadcast_to(np.asarray(w, float), (len(P),))[:, None] / 2; n = len(P)
    V = np.concatenate([P - S * wd + N * thick, P + S * wd + N * thick, P + S * wd, P - S * wd]); F = [(k * n + i, k * n + i + 1, ((k + 1) % 4) * n + i + 1, ((k + 1) % 4) * n + i) for k in range(4) for i in range(n - 1)] + [(0, n, 2 * n, 3 * n), (3 * n + n - 1, 2 * n + n - 1, n + n - 1, n - 1)]; ob = C._ob(V, F, name); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    def back(Q):
        i = np.argmin(np.linalg.norm(Q[:, None] - P[None], axis=2), 1); q = Q - P[i]; return np.stack([(q * S[i]).sum(1), L[i] + (q * D[i]).sum(1), (q * N[i]).sum(1)], 1)
    FLAT[ob.name] = Map(None, back); h = float(wd.max()); OUT[ob.name] = [(-h, 0), (h, 0), (h, float(L[-1])), (-h, float(L[-1]))]; return ob


def hoop(T, t, w=26., thick=2.4, off=4., n=17, a0=-180., a1=180., tilt=0.):
    """Strap around a limb at height t (or part of it, a0 to a1 degrees); tilt = how much higher one side sits, mm."""
    r = np.radians(np.linspace(a0, a1, n)); tt = t + tilt * np.sin(r); P = T.at(tt, r, off); N = P - T.a - T.ax * ((P - T.a) @ T.ax)[:, None]; N /= np.linalg.norm(N, axis=1, keepdims=True); return ribbon(P, N, w, thick, "hoop")


def smooth_path(P, n=6): return np.array(curve2([tuple(p) for p in P], n))


def weld(P, r=3.6, seed=1, seg=6):
    """Bead of a hand weld along points: a lumpy round bar."""
    P = np.asarray(P, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(3, int(L[-1] / 9)); q = np.stack([np.interp(np.linspace(0, L[-1], n), L, P[:, k]) for k in range(3)], 1); rng = np.random.default_rng(seed); q += rng.normal(0, .5, q.shape); return sweep([tuple(p) for p in q], r, seg)


def on(T, t, s, off=0., up=None):
    """Place on a tube: (point, outward normal, up direction)."""
    p = T.p(np.float64(t), np.float64(s), off); n = T.nrm(np.float64(t), np.float64(s)); u = np.array(up if up is not None else T.ax, float); u = unit(u - n * (u @ n)); return p, n, u


def seat(ob, p, n, up):
    """A shape modelled at the origin (its +Z outward, +Y up along the body) -> on the body."""
    return place(ob, p, tuple(n), tuple(up))


def _charts(s, limit=52.):
    """Panels keep their flat design as texture chart; everything steep or without a design gets the usual charts."""
    f = s.get("flat")
    if f is None: return _old_charts(s, limit)
    T = s["T"]; q = corners(f, T, s.get("period")); a2 = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])); V = s["V"][T] * K; a3 = np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1); top = (a2 > .42 * a3) & (q[..., 2].mean(1) > s["flat_mid"]); uv = np.zeros((len(T), 3, 2)); cid = -np.ones(len(T), int)
    if top.any():
        ids = np.nonzero(top)[0]; ed = {}                                                          # connected pieces of the upper side
        for i in ids:
            for k in range(3): e = (min(T[i, k], T[i, (k + 1) % 3]), max(T[i, k], T[i, (k + 1) % 3])); ed.setdefault(e, []).append(i)
        par = {i: i for i in ids}
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for v in ed.values():
            for j in v[1:]: par[find(j)] = find(v[0])
        r = {}
        for i in ids: cid[i] = r.setdefault(find(i), len(r))
        uv[ids] = q[ids][..., :2] / K; nc = len(r)
    else: nc = 0
    rest = np.nonzero(~top)[0]
    if len(rest): sub = dict(s, T=T[rest], G=s["G"][rest], wrap=None); u2, c2, n2 = _old_charts(sub, limit); uv[rest] = u2; cid[rest] = c2 + nc; nc += n2
    return uv, cid, nc
def _charts_checked(s, limit=52.):
    uv, cid, nc = _charts(s, limit)
    if not np.isfinite(uv).all(): print(f"[kit] ATTENTION {s.get('part')}/{s.get('tag')}: {int((~np.isfinite(uv)).sum())} bad texture coordinates, set to 0"); uv = np.nan_to_num(uv)
    return uv, cid, nc
C._charts = _charts_checked


# ------------------------------------------------------------------------------------------------ the sheet
class Sheet(C.Gun):
    """Parts of many people in one texture set. Model in real mm; it is stored at 1:K."""
    def __init__(s, name, tex=2048, material=None): super().__init__(name, tex, material or name); s.parts = {}; s.group = None; s.extra["round"] = .55

    def part(s, key): s.parts[key] = dict(origin=(0, 0, 0), name=f"{s.name}_{key}", lods=None); return key

    def add(s, part, ob, mat, bevel=0., seg=1, angle=28., where=None, look=None, flat=None, outline=None, flat_uv=True, **kw):
        """Like Gun.add. look = settings for the cloth painter (see paint.py CLOTH); flat = Map of a design that was not laid by bend()."""
        nm = ob.name; m = flat or FLAT.pop(nm, None); o = outline or OUT.pop(nm, None)
        if part not in s.parts: s.part(part)
        if bevel > 0: C.bevel(ob, bevel, seg, angle, where)
        w = list(ob["wrap"]) if "wrap" in ob and kw.get("wrap", "auto") == "auto" else None; ob.data.transform(Matrix.Scale(1 / K, 4))
        if w: ob["wrap"] = [w[0] / K, w[1] / K, w[2] / K, *w[3:]]
        r = super().add(part, ob, mat, bevel=0, **kw); r["look"] = dict(look or {}); r["outline"] = o
        if not np.isfinite(r["V"]).all() or not np.isfinite(r["N"]).all(): print(f"[kit] ATTENTION {part}/{kw.get('tag')}: {int((~np.isfinite(r['V'])).sum())} bad coordinates, {int((~np.isfinite(r['N'])).sum())} bad normals")
        if r["look"].get("fields"): r["look"]["fields"] = [([tuple(map(float, p[:2])) for p in fillet(a, 60)], h, w) for a, h, w in r["look"]["fields"]]
        r["fl"] = m.back(r["V"] * K) if m else None; r["period"] = m.period if m else None
        if m and flat_uv and r["share"] is None: r["flat"] = r["fl"]; r["flat_mid"] = float(r["fl"][:, 2].min() * .55 + r["fl"][:, 2].max() * .45) if o is not None else -1e9
        return r

    def _mark(self, **k):
        """Marks are given in real mm too."""
        q = lambda x: [q(y) for y in x] if isinstance(x, (list, tuple, np.ndarray)) else float(x) / K
        for a in ("at", "size", "depth", "reach", "w", "h", "r", "pitch", "border", "pts"):
            if k.get(a) is not None: k[a] = q(k[a])
        k["group"] = list(self.group) if self.group else None; self.marks.append(k)      # everybody is modelled in the same place: a mark only meets parts of its own person

    def mark(self, kind, **k): self._mark(kind=kind, **k)

    def rail(s, *a, **k): raise NotImplementedError

    def finish(s, cull=False):
        """Layout, work files for bake and paint, and src/<sheet>.npz with every part for the looks (metres, person space)."""
        if cull and not os.environ.get("BF_FAST"): s.cull()
        s.extra["same_uv"] = sorted({q["material"] for q in s.solids}); s.extra["clear_glass"] = True; s._layout(); out = {}; info = {}
        for key in s.parts:
            sel = [i for i, q in enumerate(s.solids) if q["part"] == key]
            if not sel: print(f"[kit] part {key} is empty"); continue
            me = s._mesh(sel, s.parts[key]["name"], (0, 0, 0)); ob = bpy.data.objects.new(s.parts[key]["name"], me); bpy.context.scene.collection.objects.link(ob); V = np.concatenate([s.solids[i]["V"][s.solids[i]["T"]].reshape(-1, 3) for i in sel]) * K * .001; N = np.concatenate([s.solids[i]["N"].reshape(-1, 3) for i in sel]); U = np.concatenate([s.solids[i]["uv"].reshape(-1, 2) for i in sel]); M = np.concatenate([np.full(len(s.solids[i]["T"]), i) for i in sel])
            u, inv = np.unique(np.round(V, 6), axis=0, return_inverse=True); out.update({f"{key}/V": u.astype(np.float32), f"{key}/F": inv.reshape(-1, 3).astype(np.int32), f"{key}/N": N.reshape(-1, 3, 3).astype(np.float32), f"{key}/uv": U.reshape(-1, 3, 2).astype(np.float32), f"{key}/S": M.astype(np.int32)}); info[key] = len(M)
        out["solid_tag"] = np.array([q["tag"] or q["mat"] for q in s.solids]); out["solid_mat"] = np.array([q["material"] for q in s.solids]); np.savez_compressed(f"{SRC}/{s.name}.npz", **out); W = C.work_dir(__file__); own = [i for i, q in enumerate(s.solids) if (q["cid"] >= 0).all() and "same" not in q]
        prm = [corners(q["fl"], q["T"], q["period"]) if q["fl"] is not None else np.full((len(q["T"]), 3, 3), 1e4) for q in (s.solids[i] for i in own)]; S = s.solids
        np.savez(os.path.join(W, s.name + ".npz"), pos=np.concatenate([S[i]["V"][S[i]["T"]] for i in own]).astype(np.float32), nrm=np.concatenate([S[i]["N"] for i in own]).astype(np.float32), uv=np.concatenate([S[i]["uv"] for i in own]).astype(np.float32), sid=np.concatenate([np.full(len(S[i]["T"]), i) for i in own]).astype(np.int32), cid=np.concatenate([S[i]["cid"] for i in own]).astype(np.int32),
                 mm=np.concatenate([1 / (s._dens * S[i]["uvs"] * S[i]["cw"][S[i]["cid"]]) for i in own]).astype(np.float32), prm=np.concatenate(prm).astype(np.float32))
        spec = dict(name=s.name, tex=s.tex, material=s.material, parts={k: dict(v, tris=info.get(k, 0)) for k, v in s.parts.items() if k in info}, sockets=[], marks=s.marks, solids=[dict(part=q["part"], mat=q["mat"], tag=q["tag"], tone=q["tone"], wrap=q["wrap"], uvs=q["uvs"], material=q["material"], dup="same" in q, look=q["look"], outline=q["outline"]) for q in S], info=dict(s.info, tris=sum(info.values())), extra=s.extra)
        json.dump(spec, open(os.path.join(W, s.name + ".json"), "w"), indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, s.name + ".blend"), compress=True)
        print(f"[kit] {s.name}: {s._dens / K:.2f} texels per real mm; triangles " + ", ".join(f"{k} {n}" for k, n in info.items()))
        n = {}
        for q in S: k = (q["part"], q["tag"]); n.setdefault(k, [0, 0]); n[k][0] += len(q["T"]); n[k][1] += 1
        print("[kit]   most: " + ", ".join(f"{a}/{b} {c}" + (f" in {d}" if d > 1 else "") for (a, b), (c, d) in sorted(n.items(), key=lambda x: -x[1][0])[:22])); return info

    def _see(s): return lambda q, cid, nc: np.ones(nc)


# ------------------------------------------------------------------------------------------------ round things: caps, cups, helmets
def on_ball(c, out, up, radii, turn=0.):
    """Flat design -> egg around c: the middle of the design looks along out, y runs towards up; radii = (across, along up, outwards). Good to about 100 degrees."""
    n = unit(out); u = np.array(up, float); u = unit(u - n * (u @ n)); r = np.cross(u, n); a = math.radians(turn); r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a); M = np.stack([r, u, n], 1); c = np.array(c, float); rad = np.array(radii, float); Rm = float(rad.mean())
    def to(F):
        rho = np.hypot(F[:, 0], F[:, 1]); a = rho / Rm; k = np.where(rho > 1e-6, np.sin(a) / np.maximum(rho, 1e-6), 1 / Rm); d = np.stack([F[:, 0] * k, F[:, 1] * k, np.cos(a)], 1); g = d / rad; g /= np.linalg.norm(g, axis=1, keepdims=True); return (d * rad + g * F[:, 2:3]) @ M.T + c
    def back(P):
        q = (P - c) @ M; d = q / rad; l = np.linalg.norm(d, axis=1, keepdims=True); d = d / l; a = np.arccos(np.clip(d[:, 2], -1, 1)); s = np.hypot(d[:, 0], d[:, 1]); k = np.where(s > 1e-9, a * Rm / np.maximum(s, 1e-9), 0); return np.stack([d[:, 0] * k, d[:, 1] * k, (l[:, 0] - 1) * np.linalg.norm(d * rad, axis=1)], 1)
    return Map(to, back, (c, M[:, 2]))


def dome(fn, th, ph, thick=4., close=False, name="dome", inner=True):
    """Shell from fn(theta deg, k) -> point, k = 0 at the crown .. 1 at the rim. th = list of angles (all around when close), ph = list of k. A closed crown when every point of k=0 is the same."""
    n, m = len(ph), len(th); P = np.array([[fn(a, k) for a in th] for k in ph], float); pole = np.ptp(P[0], axis=0).max() < .01; c = P.reshape(-1, 3).mean(0)
    # outward normals of the grid
    A = np.gradient(P, axis=0); Bq = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if close else np.gradient(P, axis=1); N = np.cross(A, Bq); l = np.linalg.norm(N, axis=2, keepdims=True); N = np.where(l > 1e-6, N / np.maximum(l, 1e-9), 0); N *= np.sign((N * (P - c)).sum(2, keepdims=True) + 1e-9)
    if pole: N[0] = unit(N[1].mean(0))
    V, F = [], []; idx = np.zeros((n, m), int)
    for i in range(n):
        for j in range(m):
            if i == 0 and pole and j: idx[i, j] = idx[0, 0]; continue
            idx[i, j] = len(V); V.append(P[i, j])
    J = m if close else m - 1
    for i in range(n - 1):
        for j in range(J): f = [idx[i, j], idx[i, (j + 1) % m], idx[i + 1, (j + 1) % m], idx[i + 1, j]]; f = list(dict.fromkeys(f)); F.append(f)
    if inner:                                                           # rim: a second ring inwards, so that the edge has thickness
        R_ = [idx[n - 1, j] for j in range(m)]; ring = []
        for j in range(m): ring.append(len(V)); V.append(P[n - 1, j] - N[n - 1, j] * thick)
        F += [[R_[j], R_[(j + 1) % m], ring[(j + 1) % m], ring[j]] for j in range(J)]; ring2 = []
        for j in range(m): ring2.append(len(V)); V.append(P[n - 2, j] - N[n - 2, j] * thick)
        F += [[ring[j], ring[(j + 1) % m], ring2[(j + 1) % m], ring2[j]] for j in range(J)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
    s = sum((f.calc_center_median() - Vector(c)).dot(f.normal) * f.calc_area() for f in bm.faces if any(v.index < n * m for v in f.verts))
    if s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


def ease(a, b, x): x = min(1., max(0., (x - a) / (b - a))); return x * x * (3 - 2 * x)


def grid_solid(P, Q=None, thick=5., name="grid", close=False, back=False):
    """Free-form cloth or plate from a grid of points P (rows, columns, 3), columns run to the right seen from outside, rows upwards or downwards. Q = lower side (default: thick below).
    close = the columns run all around. Its flat design is the unrolled grid."""
    P = np.asarray(P, float); n, m = P.shape[:2]; c = P.reshape(-1, 3).mean(0); A = np.gradient(P, axis=0); Bq = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) / 2 if close else np.gradient(P, axis=1); N = np.cross(A, Bq); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9; N = N * np.sign((N * (P - c)).sum(2).sum() + 1e-9); Q = P - N * thick if Q is None else np.asarray(Q, float)
    o = n * m; V = np.concatenate([P.reshape(-1, 3), Q.reshape(-1, 3)]); F = []; J = m if close else m - 1; ix = lambda i, j: i * m + j % m
    for i in range(n - 1):
        for j in range(J):
            F.append((ix(i, j), ix(i, j + 1), ix(i + 1, j + 1), ix(i + 1, j)))
            if back: F.append((o + ix(i + 1, j), o + ix(i + 1, j + 1), o + ix(i, j + 1), o + ix(i, j)))
    for i in (0, n - 1): F += [(ix(i, j), ix(i, j + 1), o + ix(i, j + 1), o + ix(i, j)) for j in range(J)]
    if not close:
        for j in (0, m - 1): F += [(ix(i, j), ix(i + 1, j), o + ix(i + 1, j), o + ix(i, j)) for i in range(n - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.02); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); f = [p for p in me.polygons if min(np.linalg.norm(np.array(p.center) - P.reshape(-1, 3), axis=1)) < 1e9][:]; s = 0.; pf, nf = P.reshape(-1, 3), N.reshape(-1, 3)
    for p in f:
        i = int(np.argmin(np.linalg.norm(pf - np.array(p.center), axis=1))); d = float(np.array(p.normal) @ nf[i])
        if (np.array(p.center) - pf[i]) @ nf[i] > -thick * .4: s += d * p.area
    if s < 0: me.flip_normals()
    # unrolled: x = way along the middle row, y = way along the middle column
    mr = P[n // 2]; dx = np.linalg.norm(np.diff(mr, axis=0), axis=1); x = np.concatenate([[0], np.cumsum(dx)]); x -= x[m // 2]; y = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); X, Y = np.meshgrid(x, y); Tx = Bq / (np.linalg.norm(Bq, axis=2, keepdims=True) + 1e-9); Ty = A / (np.linalg.norm(A, axis=2, keepdims=True) + 1e-9); fl = np.stack([X, Y], 2).reshape(-1, 2); tx, ty = Tx.reshape(-1, 3), Ty.reshape(-1, 3)
    def back_(R_): i = np.array([int(np.argmin(np.linalg.norm(pf - r, axis=1))) for r in R_]); q = R_ - pf[i]; return np.stack([fl[i, 0] + (q * tx[i]).sum(1), fl[i, 1] + (q * ty[i]).sum(1), (q * nf[i]).sum(1)], 1)
    L = float(np.linalg.norm(mr[0] - mr[-1])) if close else 0.; x1 = float(x[-1]) + L; FLAT[ob.name] = Map(None, back_, period=(float(x[0]), x1 - float(x[0])) if close else None); OUT[ob.name] = [(float(x[0]), 0.), (x1, 0.), (x1, float(y[-1])), (float(x[0]), float(y[-1]))]; return ob
