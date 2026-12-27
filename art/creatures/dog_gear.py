"""Attack dog, step 5 (Blender): the harness. A carrier shell fitted to the measured torso with segmented pads, pouches, belly straps, chest yoke and plate, grab handle, whip cable,
collar with receiver and the Liquidators' rust patch.   blender -b --factory-startup -P dog_gear.py -- <work folder>     out: gear.npz (mesh for the painter), gear_w.npz (weights), gear.blend"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bl_util as bu, dog_rig as R, dog_layout as L
from hard import Kit, spline, save_npz, rotm
w_ = bu.args()[0]; bu.bx.reset(); sk = np.load(os.path.join(w_, "skin.npz")); V, F, W = sk["v"].astype(float), sk["f"], sk["w"].astype(float); names = R.NAMES; ix = names.index
tri = np.concatenate([F[:, [0, 1, 2]], F[F[:, 2] != F[:, 3]][:, [0, 2, 3]]]); BV = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(map(int, t)) for t in tri]); unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
ZONES = ["carrier", "pad", "webbing", "pouch", "plastic", "metal", "rubber", "patch", "led"]; K = Kit(ZONES)
# ------------------------------------------------------------------ the torso as a smooth tube: radius over angle and length (angle 0 = up, + = right side)
YS = np.linspace(-.14, .20, 35); TH = np.linspace(-np.pi, np.pi, 97); zc = np.interp(YS, (-.14, 0, .10, .20), (.545, .500, .480, .480)); RR = np.zeros((len(YS), len(TH)))
for i, y in enumerate(YS):
    for j, t in enumerate(TH): h = BV.ray_cast(Vector((0, y, zc[i])), Vector((math.sin(t), 0, math.cos(t)))); RR[i, j] = h[3] if h[0] is not None else .1
low = np.minimum(RR, .142 + .043 * np.clip((np.abs(TH) - 1.75) / .5, 0, 1)[None]); g = lambda s: (lambda k: k / k.sum())(np.exp(-np.arange(-6, 7)**2 / (2 * s * s))); sm = low.copy()
for _ in range(2): sm = np.array([np.convolve(np.r_[r[-7:-1], r, r[1:7]], g(1.6), "valid") for r in sm]); sm = np.array([np.convolve(np.r_[[c[0]] * 6, c, [c[-1]] * 6], g(1.0), "valid") for c in sm.T]).T
sm = (sm + sm[:, ::-1]) / 2 + .0012


def surf(y, th, off=0.0):
    """Point on the smoothed torso, pushed out by off."""
    y, th = np.asarray(y, float), np.asarray(th, float); fy = np.clip((y - YS[0]) / (YS[1] - YS[0]), 0, len(YS) - 1.001); i = fy.astype(int); a = fy - i; ft = ((th + np.pi) % (2 * np.pi)) / (TH[1] - TH[0]); ft = np.clip(ft, 0, len(TH) - 1.001); j = ft.astype(int); b = ft - j
    r = (sm[i, j] * (1 - a) + sm[i + 1, j] * a) * (1 - b) + (sm[i, j + 1] * (1 - a) + sm[i + 1, j + 1] * a) * b + off; return np.stack([np.sin(th) * r, y, np.interp(y, YS, zc) + np.cos(th) * r], -1)
def normal(y, th): e = .004; a = surf(y + e, th) - surf(y - e, th); b = surf(y, th + .04) - surf(y, th - .04); n = np.cross(a, b); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * np.where((n * (surf(y, th) - np.array([0, 0, .49]) - np.asarray([0, 1, 0]) * np.asarray(y, float)[..., None])).sum(-1, keepdims=True) > 0, 1, -1)
def low_edge(y):                                           # angle at which the vest ends, from the outline in the side view
    P = L.VEST; zl = np.interp(y, P[:7, 0], P[:7, 1]); t = np.linspace(.3, 2.6, 200); z = surf(np.full(200, y), t)[:, 2]; return float(t[np.argmin(np.abs(z - zl))])


# ------------------------------------------------------------------ weights: the trunk bends with the spine, straps follow the skin
top = (np.abs(V[:, 0]) < .03) & (V[:, 2] > .55) & (V[:, 1] > -.30) & (V[:, 1] < .22); trunk = [ix(n) for n in ("pelvis", "spine_01", "spine_02", "spine_03")]; yy = np.linspace(-.20, .20, 41); TW = np.array([(W[top][:, trunk] * np.exp(-((V[top, 1] - y) / .018)**2)[:, None]).sum(0) for y in yy]); TW /= TW.sum(1, keepdims=True)
def trunk_w(p): q = np.zeros(len(names)); q[trunk] = [np.interp(p[1], yy, TW[:, k]) for k in range(4)]; return q
def skin_w(p, soft=.022):                                  # average of the skin around the nearest point
    c, *_ = BV.find_nearest(Vector(p)); d = np.linalg.norm(V - np.array(c), axis=1); g_ = np.exp(-(d / soft)**2); q = (W * g_[:, None]).sum(0); return q / q.sum()
WT = {}                                                    # group name -> function(point) giving the weights
def shell(y0, y1, a0, a1, ny, na, zone, group, lift, thick, bev=.004, edge=None, side="c", base=-.003, shape=None):
    """Curved plate on the torso: outer face, rounded border, skirt down to the body."""
    ys = np.linspace(y0, y1, ny); G = np.zeros((ny, na, 2))
    for i, y in enumerate(ys): p, q = (a0, a1) if edge is None else edge(y); G[i, :, 0] = y; G[i, :, 1] = np.linspace(p, q, na)
    if shape: G = shape(G)
    def ring(k): return np.concatenate([k[0, :-1], k[:-1, -1], k[-1, :0:-1], k[:0:-1, 0]])
    cy, ct = G[..., 0].mean(), G[..., 1].mean(); r0 = float(surf(cy, ct).__sub__([0, cy, np.interp(cy, YS, zc)]).dot(surf(cy, ct) - [0, cy, np.interp(cy, YS, zc)])**.5); ins = lambda d: np.stack([cy + (G[..., 0] - cy) * (1 - d / max((y1 - y0) / 2, .01)), ct + (G[..., 1] - ct) * (1 - d / max(np.ptp(G[ny // 2, :, 1]) / 2 * r0, .01))], -1)
    A = ins(bev); P = surf(A[..., 0], A[..., 1], lift + thick); v = [P.reshape(-1, 3)]; n = ny * na; idx = np.arange(n).reshape(ny, na); f = [(idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]) for i in range(ny - 1) for j in range(na - 1)]; last = ring(idx[..., None])[:, 0]
    for q, o in ((ring(ins(bev * .28)), lift + thick - bev * .35), (ring(G), lift + thick - bev * 1.05), (ring(G), base)): v.append(surf(q[:, 0], q[:, 1], o)); new = np.arange(len(last)) + n; n += len(last); m = len(last); f += [(last[i], last[(i + 1) % m], new[(i + 1) % m], new[i]) for i in range(m)]; last = new
    K.solid(np.concatenate(v), f, zone, group, 0, side=side, sharp=360, smooth=True); WT.setdefault(group, trunk_w)


def strap(pts, nrm, wide, thick, zone, group, side="c", across=None):
    """Webbing along points; nrm: outward direction per point."""
    p = np.asarray(pts, float); n = np.asarray(nrm, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); s = np.cross(d, n); s /= np.linalg.norm(s, axis=1, keepdims=True); n = np.cross(s, d); wd = np.broadcast_to(np.asarray(wide, float), (len(p),))[:, None] / 2; q = [p - s * wd - n * .002, p - s * (wd - .0008) + n * thick, p + s * (wd - .0008) + n * thick, p + s * wd - n * .002]; m = len(q); v = np.stack(q, 1).reshape(-1, 3); f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(p) - 1) for j in range(m - 1)] + [tuple(range(m))[::-1], tuple(range((len(p) - 1) * m, len(p) * m))]
    K.solid(v, f, zone, group, 0, side=side, sharp=360); return p, n, s


def frame_at(y, th, off): c = surf(y, th, off); n = normal(np.float64(y), np.float64(th)); f = unit(np.array([0, 1.0, 0]) - n * n[1]); u = np.cross(f, n); u = u if u[2] > 0 or abs(th) < .3 else -u; return c, np.array([f, u, n]).T      # columns: forward, up along the side, outward
def block(c, M, lo, hi, zone, group, bevel=.003, side="c", taper=1.0, **k):
    """Box in a local frame, given by its corners; taper narrows the outer face."""
    lo, hi = np.array(lo, float), np.array(hi, float); m = (lo + hi) / 2; v = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float); v = lo + v * (hi - lo); o = v[:, 2] > m[2]; v[o, :2] = m[:2] + (v[o, :2] - m[:2]) * taper; K.solid(v @ M.T + c, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], zone, group, bevel, side=side, **k)


# ------------------------------------------------------------------ carrier and pads
shell(-.108, .124, 0, 0, 8, 15, "carrier", "trunk", .0055, .004, .003, edge=lambda y: (-low_edge(y), low_edge(y)))
bands = [(.066, .119), (-.014, .058), (-.100, -.022)]
for k, (y0, y1) in enumerate(bands):
    shell(y0, y1, -.40, .40, 3, 5, "pad", "trunk", .0095, .0085, .0055); shell(y0 + .001, y1 - .001, .47, (.98, 1.02, 1.0)[k], 3, 4, "pad", "trunk", .0095, .0075, .005, side="r")
# webbing bands that hold the pads together
for y in (.0625, -.018): a = np.linspace(-.95, .95, 10); P = surf(np.full(10, y), a, .0155); strap(P, normal(np.full(10, y), a), .020, .0030, "webbing", "trunk")
# ------------------------------------------------------------------ pouches: body, flap, strap and buckle; a radio in front of them
def pouch(y, th, w, h, d, k):
    c, M = frame_at(y, th, .0085); g_ = f"pouch{k}"; WT[g_] = lambda p, q=trunk_w(c): q; x = w / 2; z = h / 2
    block(c, M, (-x, -z, -.012), (x, z, d), "pouch", g_, .0055, "r", taper=.93); block(c, M, (-x - .0018, z * .10, d - .002), (x + .0018, z + .0025, d + .0042), "pouch", g_, .0022, "r"); block(c, M, (-x - .0018, z - .0015, -.004), (x + .0018, z + .0035, d + .0040), "pouch", g_, 0, "r")
    block(c, M, (-.0100, -z * .62, d - .001), (.0100, z * .62, d + .0066), "webbing", g_, 0, "r"); block(c, M, (-.0125, -z * .22, d + .003), (.0125, z * .12, d + .0110), "plastic", g_, .0022, "r", taper=.85)
pouch(-.066, 1.40, .066, .078, .027, 0); pouch(.012, 1.46, .062, .074, .025, 1)
c, M = frame_at(.094, .72, .0165); WT["radio"] = lambda p, q=trunk_w(c): q      # flat receiver on the right shoulder pad
# ------------------------------------------------------------------ belly straps with buckles
def tight(y, a, off):
    """The strap lies on the real skin, only small dents are bridged."""
    r = np.array([max((BV.ray_cast(Vector((0, y + d, np.interp(y, YS, zc))), Vector((math.sin(t), 0, math.cos(t))))[3] or 0) for d in (-.012, 0, .012)) for t in a]); r = np.maximum(r, (np.roll(r, 1) + np.roll(r, -1)) / 2 * (np.arange(len(a)) % (len(a) - 1) > 0)) + off; return np.stack([np.sin(a) * r, np.full(len(a), y), np.interp(y, YS, zc) + np.cos(a) * r], 1)
for k, y in enumerate(L.GIRTH):
    e = low_edge(y) - .10; a = np.linspace(e, 2 * np.pi - e, 13); P = tight(y, a, .0036); strap(P, normal(np.full(13, y), a), .034, .0032, "webbing", "trunk"); c, M = frame_at(y, e + .42, .0055); WT[f"buckle{k}"] = lambda p, q=trunk_w(c): q
    block(c, M, (-.0205, -.0190, -.002), (.0205, .0190, .0085), "plastic", f"buckle{k}", .0028, "r", taper=.88); block(c, M, (-.0130, -.0110, .0080), (.0130, .0110, .0108), "plastic", f"buckle{k}", 0, "r"); block(c, M, (-.0215, .0200, -.001), (.0215, .0265, .0062), "metal", f"buckle{k}", 0, "r")
# ------------------------------------------------------------------ chest yoke: straps over the front of the shoulders to a plate on the breast
def onto(p, off, aim=(0, .17, .50)):
    """Point on the skin along the line from inside towards p."""
    o = np.array(aim, float); d = unit(np.array(p, float) - o); h = BV.ray_cast(Vector(o), Vector(d)); q = np.array(h[0]); n = np.array(h[1]); n = n if n @ d > 0 else -n; return q + n * off, n
raw = spline([(.070, .106, .600), (.082, .160, .590), (.082, .215, .545), (.062, .262, .485), (.034, .290, .440)], 4); pn = [onto(p, .0060) for p in raw]; P = np.array([a for a, _ in pn]); N = np.array([b for _, b in pn]); k_ = np.array([.25, .5, .25])
for _ in range(3): P[1:-1] = P[:-2] * .25 + P[1:-1] * .5 + P[2:] * .25; N[1:-1] = N[:-2] * .25 + N[1:-1] * .5 + N[2:] * .25
N /= np.linalg.norm(N, axis=1, keepdims=True); P = np.array([p + n * max(0, .0068 - (p - onto(p, 0)[0]) @ n) for p, n in zip(P, N)]); WT["yoke"] = lambda p: skin_w(p, .035); strap(P, N, .036, .0042, "webbing", "yoke", side="r")
i = 9; M = np.array([unit(P[i + 1] - P[i - 1]), np.cross(N[i], unit(P[i + 1] - P[i - 1])), N[i]]).T; WT["slide"] = lambda p, q=skin_w(P[i], .035): q; block(P[i], M, (-.0140, -.0225, .000), (.0140, .0225, .0095), "plastic", "slide", .0024, "r", taper=.9); block(P[i], M, (-.0045, -.0190, .0090), (.0045, .0190, .0115), "metal", "slide", 0, "r")
cx = np.linspace(-1, 1, 7); cz = np.linspace(-1, 1, 5); rows = []
for b in cz: rows.append([onto((a * .046 * (1 - .22 * max(-b, 0)), .30, .438 + b * .036), .0105, (0, .16, .455)) for a in cx])
Q = np.array([[p for p, _ in r] for r in rows]); NQ = np.array([[n for _, n in r] for r in rows]); mid = Q.mean((0, 1)); idx = np.arange(35).reshape(5, 7); ring = lambda k: np.concatenate([k[0, :-1], k[:-1, -1], k[-1, :0:-1], k[:0:-1, 0]]); WT["plate"] = lambda p, q=skin_w(mid, .05): q; inn = mid + (Q - mid) * .92; v = [inn.reshape(-1, 3) + NQ.reshape(-1, 3) * .0085]; f = [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) for i in range(4) for j in range(6)]; last = ring(idx[..., None])[:, 0]; n = 35
for sc, off in ((.985, .0066), (1.0, .0025), (1.0, -.008)): q = ring(mid + (Q - mid) * sc) + ring(NQ) * off; v.append(q); m = len(q); new = np.arange(m) + n; n += m; f += [(last[i], new[i], new[(i + 1) % m], last[(i + 1) % m]) for i in range(m)]; last = new
K.solid(np.concatenate(v), f, "pad", "plate", 0, sharp=360, smooth=True)
raw = spline([(0, .285, .405), (0, .262, .368), (0, .205, .338), (0, .130, .322), (0, .060, .330)], 2); pn = [onto(p, .0040, (0, p[1] * .8 + .02, .46)) for p in raw]; P = np.array([a for a, _ in pn]); N = np.array([b for _, b in pn]); P[:, 0] = 0; N[:, 0] = 0; WT["keel"] = lambda p: skin_w(p, .05); strap(P, N, .032, .0034, "webbing", "keel")
# ------------------------------------------------------------------ grab handle, whip cable with its socket
h0, h1 = surf(.050, 0, .018), surf(-.062, 0, .018); WT["handle"] = trunk_w; arc = spline([h0, h0 + [0, -.006, .020], h0 * .72 + h1 * .28 + [0, 0, .040], (h0 + h1) / 2 + [0, 0, .044], h0 * .28 + h1 * .72 + [0, 0, .040], h1 + [0, .006, .020], h1], 2); K.tube(arc, np.interp(np.linspace(0, 1, len(arc)), (0, .22, .30, .70, .78, 1), (.0050, .0050, .0082, .0082, .0050, .0050)), "rubber", "handle", n=7)
for q in (h0, h1): block(q, np.eye(3), (-.013, -.010, -.006), (.013, .010, .004), "webbing", "handle", 0)
c = surf(.093, .0, .019); WT["whip"] = lambda p, q=trunk_w(c): q; block(c, np.eye(3), (-.020, -.022, -.006), (.020, .020, .013), "plastic", "whip", .0040, taper=.88); K.cyl(c + [.004, -.002, .011], c + [.004, -.008, .034], .0078, "metal", "whip", n=8, bevel=.0014, r2=.0062); K.cyl(c + [.004, -.008, .033], c + [.004, -.015, .055], .0052, "rubber", "whip", n=8, bevel=.0012, r2=.0040)
K.tube(spline([c + [.004, -.014, .053], c + [.003, -.036, .108], c + [0, -.085, .160], c + [-.004, -.150, .180], c + [-.008, -.215, .163]], 4), np.linspace(.0032, .0017, 17), "rubber", "whip", n=5); e = c + [-.008, -.215, .163]; K.cyl(e + [0, .003, .0006], e + [0, -.012, -.0050], .0032, "plastic", "whip", n=6, bevel=0); WT["whip"] = lambda p, q=trunk_w(c): q
# ------------------------------------------------------------------ collar: band in the plane between neck and head, receiver box with a lamp, D ring
n_, c0 = unit(L.COLLAR_N), L.COLLAR_C; e1 = np.array([1.0, 0, 0]); e2 = np.cross(n_, e1); e2 = e2 if e2[2] < 0 else -e2; ang = np.linspace(0, 2 * np.pi, 21)[:-1]; rad = []
for a in ang: d = np.cos(a) * e1 + np.sin(a) * e2; h = BV.ray_cast(Vector(c0), Vector(d)); rad.append(min(h[3], .12))
rad = np.array(rad); rad = (rad + np.array([rad[int(round(((np.pi - a) % (2 * np.pi)) / (2 * np.pi) * 20)) % 20] for a in ang])) / 2
raw_ = rad.copy()
for _ in range(2): rad = rad * .5 + (np.roll(rad, 1) + np.roll(rad, -1)) * .25
rad = np.maximum(rad, raw_ + .0010) + .0012
cw = np.mean([skin_w(c0 + (np.cos(a) * e1 + np.sin(a) * e2) * r, .03) for a, r in zip(ang, rad)], 0); WT["collar"] = lambda p, q=cw: q
def band(r0, r1, h, zone, grp):
    d = np.cos(ang)[:, None] * e1 + np.sin(ang)[:, None] * e2; q = [c0 + d * (rad + r0)[:, None] - n_ * h, c0 + d * (rad + r1)[:, None] - n_ * (h - .0010), c0 + d * (rad + r1)[:, None] + n_ * (h - .0010), c0 + d * (rad + r0)[:, None] + n_ * h]; m = len(q); k = len(ang); v = np.stack(q, 1).reshape(-1, 3); K.solid(v, [(i * m + j, i * m + j + 1, ((i + 1) % k) * m + j + 1, ((i + 1) % k) * m + j) for i in range(k) for j in range(m - 1)], zone, grp, 0, sharp=360)
band(-.002, .0062, .0155, "webbing", "collar")
def on_collar(a): i = int(round(a / (2 * np.pi) * 20)) % 20; d = np.cos(ang[i]) * e1 + np.sin(ang[i]) * e2; t = -np.sin(ang[i]) * e1 + np.cos(ang[i]) * e2; return c0 + d * (rad[i] + .0055), np.array([t, n_, d]).T
c, M = on_collar(math.radians(63)); block(c, M, (-.0240, -.0170, -.001), (.0240, .0170, .0195), "plastic", "collar", .0040, taper=.90); block(c, M, (-.0200, -.0115, .0190), (.0060, .0115, .0212), "rubber", "collar", 0); block(c, M, (.0105, -.0040, .0190), (.0170, .0040, .0216), "led", "collar", 0); K.cyl(c + M @ [-.019, .014, .010], c + M @ [-.019, .036, .010], .0034, "rubber", "collar", n=5, bevel=0)
c, M = on_collar(math.radians(126)); block(c, M, (-.0125, -.0185, -.001), (.0125, .0185, .0062), "metal", "collar", .0018); block(c, M, (-.0065, -.0125, .0055), (.0065, .0125, .0076), "plastic", "collar", 0)
c, M = on_collar(math.radians(270)); t = np.linspace(0, np.pi, 8); K.tube([c + M @ [np.cos(x) * .012, -.006 - np.sin(x) * .013, .0045 + np.sin(x) * .0045] for x in t], .0019, "metal", "collar", n=5)
# ------------------------------------------------------------------ patches: never mirrored, so the mark reads the same on both sides
for sg, nm in ((1, "patch_r"), (-1, "patch_l")):
    th = sg * .735; y0, y1 = -.010, .054; WT[nm] = trunk_w; ys = np.linspace(y0, y1, 4); hs = np.linspace(-.021, .021, 3); r = np.linalg.norm(surf(.02, th) - [0, .02, np.interp(.02, YS, zc)]); G = np.array([[surf(y, th - sg * h / r, .0182) for y in ys] for h in hs]); G2 = np.array([[surf(y, th - sg * h / r, .0150) for y in ys] for h in hs]); idx = np.arange(12).reshape(3, 4); f = [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) for i in range(2) for j in range(3)]; a = ring(idx[..., None])[:, 0]; b = ring(G2); m = len(b); f += [(a[i], a[(i + 1) % m], 12 + (i + 1) % m, 12 + i) for i in range(m)]; K.solid(np.concatenate([G.reshape(-1, 3), b]), f, "patch", nm, 0, sharp=360)
G = mid + (Q[1:4, 1:6] - mid) * .92 + NQ[1:4, 1:6] * .0104; G2 = G - NQ[1:4, 1:6] * .003; idx = np.arange(15).reshape(3, 5); f = [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) for i in range(2) for j in range(4)]; a = ring(idx[..., None])[:, 0]; b = ring(G2); m = len(b); f += [(a[i], a[(i + 1) % m], 15 + (i + 1) % m, 15 + i) for i in range(m)]; WT["patch_c"] = WT["plate"]; K.solid(np.concatenate([G.reshape(-1, 3), b]), f, "patch", "patch_c", 0, sharp=360)
# ------------------------------------------------------------------ join, unwrap, weigh
bones = sorted({p["w"] for p in K.parts}); print("[gear]", len(K.parts), "parts", K.tri_count(), "tris", {z: sum((2 if p["side"] == "r" else 1) * sum(len(q) - 2 for q in p["f"]) for p in K.parts if p["zone"] == z) for z in ZONES})
o = K.finish("gear", bones, angle=60, margin=.0022, mirror_bone=lambda b: b, uv_scale={"patch": 1.7, "led": 1.3, "plastic": 1.15}, keep_sharp=48); save_npz(o, os.path.join(w_, "gear.npz"), ZONES)
gn = [g.name for g in o.vertex_groups]; dom = [gn[max(v.groups, key=lambda g: g.weight).group] for v in o.data.vertices]; P = bu.verts(o).astype(float); swap = np.array([names.index(n[:-1] + {"l": "r", "r": "l"}[n[-1]]) if n[-2:] in ("_l", "_r") else i for i, n in enumerate(names)])
GW = np.zeros((len(P), len(names)))
for i, (p, g_) in enumerate(zip(P, dom)): s = p[0] < 0 and g_ in ("yoke", "slide"); q = WT[g_](p * [-1, 1, 1] if s else p); GW[i] = q[swap] if s else q
keep = np.argsort(-GW, 1)[:, :4]; m = np.zeros_like(GW, bool); np.put_along_axis(m, keep, True, 1); GW = np.where(m, GW, 0); GW /= GW.sum(1, keepdims=True); np.savez(os.path.join(w_, "gear_w.npz"), w=GW.astype(np.float32), bones=np.array(names))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(w_, "gear.blend")); print("[gear] size", np.round(P.min(0), 3), np.round(P.max(0), 3))
