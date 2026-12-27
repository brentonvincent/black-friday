"""Black Friday - textures of the first-person arms: fp_glove_a/_n/_orm and fp_sleeve_a/_n/_orm (2048, written to art/out/tex, cooked by tools/bake or bfcook).
Run after build.py:  ~/gen3d/.venv/bin/python -B art/fparms/paint.py [glove] [sleeve]          (about a minute each)
Nothing is drawn by hand: every texel knows its place on the hand in millimetres, the pieces of glove.py say what is sewn there, and height, colour and roughness follow from that.
The alpha channel of the colour marks what takes the colour of the player (DrawItem::tint, "tint_from": "alpha")."""
import os, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "4")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from work import WORK
import numpy as np, numba as nb, cv2
from scipy import ndimage as ndi
from skimage import measure
import rig as R, hand as H, glove as GL, sleeve as SL, bfread as BR
RES = 2048; OUT = os.path.normpath(os.path.join(HERE, "..", "out", "tex"))
smooth = GL.smooth; unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---- from triangles to texels ----
@nb.njit(cache=True)
def _raster(uv, res, tri, bc, near):
    for f in range(len(uv)):
        ax, ay = uv[f, 0, 0] * res, uv[f, 0, 1] * res; bx, by = uv[f, 1, 0] * res, uv[f, 1, 1] * res; cx, cy = uv[f, 2, 0] * res, uv[f, 2, 1] * res
        det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(det) < 1e-9: continue
        ha = abs(det) / (np.hypot(cx - bx, cy - by) + 1e-9); hb = abs(det) / (np.hypot(cx - ax, cy - ay) + 1e-9); hc = abs(det) / (np.hypot(bx - ax, by - ay) + 1e-9)
        for y in range(max(0, int(min(ay, by, cy)) - 4), min(res, int(max(ay, by, cy)) + 5)):
            for x in range(max(0, int(min(ax, bx, cx)) - 4), min(res, int(max(ax, bx, cx)) + 5)):
                px, py = x + .5, y + .5; w1 = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / det; w2 = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / det; w0 = 1 - w1 - w2
                d = min(w0 * ha, w1 * hb, w2 * hc)
                if d > near[y, x] and d > -3.2: near[y, x] = d; tri[y, x] = f; bc[y, x, 0] = w0; bc[y, x, 1] = w1; bc[y, x, 2] = w2


class Texels:
    """The covered texels of a layout (three more around every chart) as flat lists."""
    def __init__(o, uv, res=RES):
        tri = np.full((res, res), -1, np.int64); bc = np.zeros((res, res, 3)); near = np.full((res, res), -9.0); _raster(uv, res, tri, bc, near); o.res = res; o.y, o.x = np.nonzero(tri >= 0); o.tri = tri[o.y, o.x]; o.bc = bc[o.y, o.x]; o.at = np.full((res, res), -1, np.int64); o.at[o.y, o.x] = np.arange(len(o.y)); o.map = tri; o.n = len(o.y); o.inside = near[o.y, o.x] >= -.5
    def mix(o, corner):                                          # corner: (triangles, 3, k)
        return np.einsum("ni,nik->nk", o.bc, corner[o.tri])
    def grid(o, v, fill=0.0): g = np.full((o.res, o.res) + v.shape[1:], fill, float); g[o.y, o.x] = v; return g
    def spread(o, g):                                            # paints the gaps between the charts with the nearest colour, so that no mip level mixes in something else
        have = np.zeros((o.res, o.res), bool); have[o.y, o.x] = True; ix = ndi.distance_transform_edt(~have, return_distances=False, return_indices=True); return g[ix[0], ix[1]]
    def slope(o, h):
        """d h / d texel, x and y, from the neighbours that lie on the same chart."""
        g = np.full((o.res + 2, o.res + 2), np.nan); g[o.y + 1, o.x + 1] = h; Y, X = o.y + 1, o.x + 1; out = []
        for dy, dx in ((0, 1), (1, 0)):
            a, b, c = g[Y - dy, X - dx], h, g[Y + dy, X + dx]; f, k = c - b, b - a; f = np.where(np.isnan(f), k, f); k = np.where(np.isnan(k), f, k); out.append(np.nan_to_num(.5 * (f + k)))
        return np.stack(out, 1)
    def blur(o, h, s):
        w = np.zeros((o.res, o.res), np.float32); w[o.y, o.x] = 1; g = np.zeros((o.res, o.res), np.float32); g[o.y, o.x] = h; return (cv2.GaussianBlur(g, (0, 0), s) / np.maximum(cv2.GaussianBlur(w, (0, 0), s), 1e-4))[o.y, o.x].astype(float)


def surface_gradient(P3, uv, res):
    """Per triangle: matrix that turns (dh/dx, dh/dy) per texel into the slope along the surface (3 vector, mm per mm)."""
    e1, e2 = P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]; w1, w2 = (uv[:, 1] - uv[:, 0]) * res, (uv[:, 2] - uv[:, 0]) * res; det = w1[:, 0] * w2[:, 1] - w2[:, 0] * w1[:, 1]; det = np.where(np.abs(det) < 1e-9, 1e-9, det)[:, None]
    J = np.stack([(e1 * w2[:, 1:] - e2 * w1[:, 1:]) / det, (e2 * w1[:, :1] - e1 * w2[:, :1]) / det], 2); G = np.einsum("nki,nkj->nij", J, J) + np.eye(2) * 1e-9; return np.einsum("nki,nij->nkj", J, np.linalg.inv(G)), np.sqrt(np.abs(np.linalg.det(G)))


# ---- noise in space: no seams where the layout has some ----
@nb.njit(cache=True)
def _h(x, y, z, s):
    n = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (s * 2654435); n &= 0x7fffffff; n = ((n >> 13) ^ n) * 1274126177 & 0x7fffffff; n = ((n >> 11) ^ n) * 668265263 & 0x7fffffff; return n / 2147483647.0
@nb.njit(parallel=True, cache=True)
def _noise(P, s):
    out = np.empty(len(P))
    for i in nb.prange(len(P)):
        x, y, z = P[i]; ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); fx, fy, fz = x - ix, y - iy, z - iz; ux, uy, uz = [t * t * t * (t * (t * 6 - 15) + 10) for t in (fx, fy, fz)]; v = 0.0
        for a in range(2):
            for b in range(2):
                for c in range(2):
                    q = _h(ix + a, iy + b, iz + c, s) * 6.28318530718; w = _h(ix + a, iy + b, iz + c, s + 77) * 2 - 1; r = np.sqrt(max(0.0, 1 - w * w)); g = np.cos(q) * r * (fx - a) + np.sin(q) * r * (fy - b) + w * (fz - c)
                    v += g * (ux if a else 1 - ux) * (uy if b else 1 - uy) * (uz if c else 1 - uz)
        out[i] = v * 1.5
    return out
def fbm(P, size, octaves=4, seed=0, ridged=False):               # about -1..1; size = mm of the largest lump
    v = np.zeros(len(P)); a, n = 1.0, 0.0
    for k in range(octaves):
        q = _noise(P * (2.03 ** k / size) + 17.3 * k + seed * 3.7, seed + k); v += a * ((1 - 2 * np.abs(q)) if ridged else q); n += a; a *= .5
    return v / n
@nb.njit(parallel=True, cache=True)
def _cells(P, s):
    f1 = np.empty(len(P)); f2 = np.empty(len(P)); who = np.empty(len(P))
    for i in nb.prange(len(P)):
        x, y, z = P[i]; ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); a = b = 9.0; w = 0.0
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                for dz in range(-1, 2):
                    X, Y, Z = ix + dx, iy + dy, iz + dz; d = (X + _h(X, Y, Z, s) - x) ** 2 + (Y + _h(X, Y, Z, s + 1) - y) ** 2 + (Z + _h(X, Y, Z, s + 2) - z) ** 2
                    if d < a: b = a; a = d; w = _h(X, Y, Z, s + 3)
                    elif d < b: b = d
        f1[i] = np.sqrt(a); f2[i] = np.sqrt(b); who[i] = w
    return f1, f2, who


# ---- sewing ----
def stitches(T, d, level, scale, mask=None, length=2.5, gap=1.0, width=.42, seed=0):
    """Rows of thread along the line where the distance d (mm) equals level. Returns height (0..1) and coverage (0..1) per texel. scale: texels per mm."""
    g = T.grid(np.where(T.inside, d, np.nan), np.nan); hi = np.zeros((T.res, T.res), np.float32); rng = np.random.default_rng(seed); sc = T.grid(scale, 7.0); ok = T.grid(np.ones(T.n) if mask is None else mask.astype(float), 0.0); SS = 4
    for c in measure.find_contours(g, level):
        if len(c) < 6: continue
        seg = np.linalg.norm(np.diff(c, axis=0), axis=1); k = np.clip(c.astype(int), 0, T.res - 1); s = np.r_[0, np.cumsum(seg / sc[k[:-1, 0], k[:-1, 1]])]; at = rng.uniform(0, 1.5)
        while at + length < s[-1]:
            p = np.array([[np.interp(at + q, s, c[:, 1]), np.interp(at + q, s, c[:, 0])] for q in (0, length * .5, length)]); m = p[1].astype(int); at += length + gap
            if ok[min(m[1], T.res - 1), min(m[0], T.res - 1)] < .5: continue
            pts = np.round((p + 0.0) * 16).astype(np.int32); w = max(1, int(round(2 * width * sc[m[1], m[0]]))); cv2.polylines(hi, [pts.reshape(-1, 1, 2)], False, 1.0, w, cv2.LINE_AA, 4)
    soft = cv2.GaussianBlur(hi, (0, 0), 1.1); v = np.clip(soft * 1.25, 0, 1)[T.y, T.x]; return np.sqrt(v), hi[T.y, T.x].astype(float)
def groove(d, at, w): return np.exp(-((d - at) / w) ** 2)
def polyline(x, z, pts):
    d = np.full(len(x), 1e9); pts = np.asarray(pts, float)
    for a, b in zip(pts[:-1], pts[1:]): e = b - a; t = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - t * e[0], z - a[1] - t * e[1]))
    return d


def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - .055)
def save(name, T, col, n, orm):
    """col: rgb linear + accent mask; n: normal in the tangent frame; all per texel."""
    A = T.spread(T.grid(np.c_[srgb(col[:, :3]), np.clip(col[:, 3], 0, 1)])); n = unit(n); N = T.spread(T.grid(n * .5 + .5)); O = T.spread(T.grid(np.clip(orm, 0, 1))); q = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(f"{OUT}/{name}_a.png", q(A)[..., [2, 1, 0, 3]]); cv2.imwrite(f"{OUT}/{name}_n.png", q(N)[..., ::-1]); cv2.imwrite(f"{OUT}/{name}_orm.png", q(O)[..., ::-1]); print(f"{name}: covered {T.n / T.res ** 2 * 100:.0f} %, colour {np.round(col[:, :3].mean(0), 3)}, rough {orm[:, 1].mean():.2f}")


def frames(name, uv):
    """Normal, tangent and bitangent of the game mesh per triangle corner, read back from the file: exactly what the shader mixes."""
    m = BR.corners("fp_arms", f"{name}_0", side=1); key = lambda a: np.round(a.reshape(-1, 2) * 2 ** 18).astype(np.int64); F = m["uv"]; order = {}
    for i, k in enumerate(map(bytes, key(F).reshape(len(F), -1).view(np.uint8).reshape(len(F), -1))): order[k] = i
    k = key(uv).reshape(len(uv), -1); r = np.zeros((len(uv), 3), int); roll = [[0, 1, 2], [1, 2, 0], [2, 0, 1]]; found = np.zeros(len(uv), bool)
    for t in roll:
        kk = key(uv[:, t]).reshape(len(uv), -1)
        for i, b in enumerate(map(bytes, kk.view(np.uint8).reshape(len(uv), -1))):
            if not found[i] and b in order: r[i] = order[b]; found[i] = True; inv = np.argsort(t); r[i] = [order[b] * 3 + inv[j] for j in range(3)]
    assert found.all(), f"{(~found).sum()} triangles of the layout are not in fp_arms.bfm: run build.py first"
    pick = lambda a: a.reshape(-1, a.shape[-1])[r]; return pick(m["N"]), pick(m["T"]), pick(m["S"])
def to_tangent(T, hi, corner):
    N, G, S = corner; n = unit(T.mix(N)); t = T.mix(G); t = unit(t - n * (n * t).sum(1, keepdims=True)); b = np.cross(n, t) * T.mix(S); return np.stack([(hi * t).sum(1), (hi * b).sum(1), np.maximum((hi * n).sum(1), .08)], 1)


# ---- the glove ----
def glove():
    t0 = time.time(); h = H.build(); P, Q, C = h["P"], h["Q"], h["C"].astype(str); L = np.load(f"{WORK}/layout.npz"); uv = L["uv"]; N = H.normals(P, Q); F = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); T = Texels(uv); ch = np.array([GL.CH[c] for c in np.r_[C, C]])[T.tri]
    p = T.mix(P[F]); n0 = unit(T.mix(N[F])); G, area = surface_gradient(P[F], uv, RES); scale = 1 / np.sqrt(area[T.tri] + 1e-9); print(f"glove: {T.n / 1e6:.2f} million texels, {np.median(scale):.1f} per mm, {time.time() - t0:.0f} s")
    c = GL.coords(p, n0, ch); d = GL.pieces(c); f, t, a, s, x, y, z, ny = c["f"], c["t"], c["a"], c["s"], c["x"], c["y"], c["z"], c["ny"]; L0, L1 = c["L"][:, 0], c["L"][:, 1]; palm = f == 0; fin = f >= 2; th = f == 1
    wob = fbm(p, 9, 3, 3) * .55; d["leather"] = d["leather"] + wob * .6; mask = lambda q: np.clip(.5 - q / .16, 0, 1); skin = smooth((z - 33.4) / .5) * palm
    guard, pads, leather = mask(d["guard"]), np.maximum.reduce([mask(d["pad1"]), mask(d["pad2"]), mask(d["padt"])]), mask(d["leather"]); patch, saddle = mask(d["patch"]) * leather, mask(d["saddle"]); strap, tab, hem = mask(d["strap"]), mask(d["tab"]), mask(d["hem"])
    rubber = np.maximum(guard, pads); band = np.maximum(strap, hem) * (1 - skin); lea = np.clip(np.maximum(leather, saddle) - rubber - band - skin, 0, 1); cloth = np.clip(1 - rubber - band - lea - skin, 0, 1)
    rel = GL.relief(c, d); lump = fbm(p, 26, 4, 1); mid = fbm(p, 7, 4, 2); fine = fbm(p, 1.5, 3, 4)
    # --- shapes
    e = np.where(fin, t - L0, np.where(th, t - L0, 99.0)); e2 = np.where(fin, t - L0 - L1, np.where(th, t - L0 - L1, 99.0)); inner = smooth((np.abs(a) - 62) / 26) * (fin | th); outer = 1 - smooth((np.abs(a) - 62) / 24)
    hh = rel.copy(); crease = np.zeros(T.n); cw = 1.1 * fbm(np.c_[s * .55 + f * 40, t * .2, 0 * t], 5, 2, 8)
    for q0, off, dep, w in ((e, -2.6, .42, .62), (e, .2, .62, .75), (e, 3.0, .36, .60), (e2, -1.6, .40, .60), (e2, .9, .50, .70), (e, -9.5, .16, .7), (e, 9.0, .15, .7)):
        k = groove(q0 + cw, off, w) * inner; hh -= dep * k * (1 - .5 * pads); crease = np.maximum(crease, k * dep * 1.7)
    root = np.where(fin, t - 19.0, 99.0)                         # the fold at the root of a finger
    k = groove(root + cw, 0, .9) * inner; hh -= .5 * k; crease = np.maximum(crease, k * .8)
    for pts, dep, w in (([(-32, -80), (-15, -70), (-5, -52), (-1, -30), (-5, -10), (-9, 0)], .70, 1.1), ([(-36, -76), (-12, -66), (12, -50), (30, -36)], .50, .9), ([(40, -60), (22, -70), (4, -76), (-12, -84)], .55, .95), ([(6, -58), (9, -36), (8, -14)], .28, .8), ([(-24, -42), (-14, -34), (-9, -20)], .30, .8), ([(24, -58), (22, -42), (27, -22)], .24, .7)):
        q = polyline(x + 1.6 * mid, z + 1.6 * fbm(p, 8, 3, 9), pts); k = np.exp(-(q / w) ** 2) * palm * smooth((-.12 - ny) / .25); hh -= dep * k; crease = np.maximum(crease, k * dep * 1.3)
    hh += lea * (.16 * fbm(p * [1, 1, .55], 5.5, 3, 11, True) + .10 * lump)                             # soft wrinkles of worn leather
    acc = smooth((7.2 - np.abs(e)) / 1.5) * outer * fin + smooth((7.5 - np.abs(e - 1)) / 1.5) * outer * th; hh += .42 * acc * (.5 + .5 * np.cos(np.where(fin | th, e, 0) * 2 * np.pi / 2.7)) * (1 - pads) * (1 - lea)       # stretch panel over the joints
    wr = palm * smooth((z + 12) / 8) * smooth((6.5 - z) / 3); hh += wr * .55 * np.sin((z + 1.7 * lump * 2 + .6 * mid) * 2 * np.pi / 4.6) * (.6 + .4 * mid)                                            # gathers in front of the strap
    hh += cloth * (.34 * fbm(p * [.8, 1, .8], 11, 3, 12) + .10 * mid)
    # --- the pieces: edges, slots, seams
    hh += .32 * smooth(-d["leather"] / 1.1) * (1 - rubber) * (1 - band) - .42 * groove(d["leather"], .25, .38) * (1 - rubber) * (1 - band); hh -= .30 * groove(d["tip"], 0, .34) * (fin | th)
    cap = d["cap"]; near = np.exp(-(cap / 2.6) ** 2); hh += (fin | th) * (.34 * np.exp(-((cap - 1.5) / 1.1) ** 2) - .62 * groove(cap, 0, .42) + .20 * near * np.sin((np.where(np.abs(c["u"]) > 5.5, t, c["u"]) + .5 * mid) * 2 * np.pi / 2.5) * smooth((cap - .5) / 1.2)); hh += .42 * smooth(-d["touch"] / .9) - .40 * groove(d["touch"], .2, .36)          # finger ends: closing seam with puckers, sewn-on pad
    u = x - np.array([R.FINGER[k]["at"][0] for k in R.FINGERS])[np.abs(x[:, None] - np.array([R.FINGER[k]["at"][0] for k in R.FINGERS])).argmin(1)]; zc = z - np.interp(x, GL.HX, GL.HZ) + 1.0
    slot = np.zeros(T.n)
    for q in (-4.4, 0.0, 4.4): slot = np.maximum(slot, np.clip(.5 - GL.rbox(u, zc - q, 5.4 - abs(q) * .18, .85, .8) / .35, 0, 1))
    hh -= .85 * slot * guard; hh -= .35 * groove(d["guard"], -3.0, .35) * guard; hh -= .5 * groove(d["guard"], .25, .4); hh -= .28 * groove(np.minimum(np.minimum(d["pad1"], d["pad2"]), d["padt"]), .25, .4) * (fin | th)
    hh -= .35 * groove(d["patch"], .2, .35) * leather + .30 * groove(d["saddle"], .2, .35) * (1 - rubber); hh -= .5 * groove(d["strap"], .3, .45) * palm; hh -= .35 * groove(d["tab"], .2, .35) * strap
    web = np.zeros(T.n); m = strap * (1 - tab); web = m * (.10 * np.sin(z * 2 * np.pi / 1.25) + .07 * np.sin((x + y) * 2 * np.pi / 1.6)); hh += web                                               # woven strap
    # --- thread
    row = np.zeros(T.n); rowh = np.zeros(T.n); no = (rubber < .3) & (band < .3) & (skin < .1)
    for name, lev, m, k in (("leather", -1.5, no & ((np.abs(a) < 112) | palm), 1), ("leather", -3.4, no & palm & (saddle < .3), 2), ("patch", -1.5, no & palm, 3), ("saddle", -1.5, no, 4), ("strap", -1.4, tab < .3, 5), ("tab", -1.4, tab > .5, 6), ("hem", -2.2, palm, 7), ("guard", 1.5, (rubber < .2) & (band < .3), 8), ("cap", 2.0, no & (fin | th), 9), ("touch", -1.3, no & (fin | th), 10)):
        v, cov = stitches(T, d[name], lev, scale, m, seed=k); hh -= .16 * groove(d[name], lev, .55) * m; rowh = np.maximum(rowh, v); row = np.maximum(row, cov)
    hh += .26 * rowh
    # --- the stuff itself
    f1, f2, who = _cells(p / 1.25, 5); hh += lea * (.075 * smooth((f2 - f1) / .28) - .02 * f1) * (1 - .55 * np.clip(lump + .3, 0, 1)); U = np.where(palm, x * .92 + y * .5, s); V = np.where(palm, z, t); tw = np.sin((U + V * .55) * 2 * np.pi / .86); rip = np.maximum(np.cos(U * 2 * np.pi / 5.4), np.cos(V * 2 * np.pi / 5.4)) ** 24
    hh += cloth * (.038 * tw + .085 * rip * (1 - acc)); hh += rubber * .02 * fine; hh += hem * .06 * np.sin((x * 1.1 + y) * 2 * np.pi / 1.3) * (1 - skin); hh += skin * (.05 * fine + .03 * f1)
    # --- colours (linear)
    low = T.blur(hh, 9.0); cav = np.clip((low - hh) / .55, 0, 1); high = np.clip((hh - low) / .45, 0, 1); worn = np.clip(.42 + .9 * lump + .55 * mid, 0, 1); touch = np.clip(patch * .9 + inner * smooth((np.where(fin, t, 0) - 20) / 15) * .55 + mask(d["tip"]) * .55 * (np.abs(a) > 60) + saddle * .7, 0, 1)
    col = lambda *v: np.array(v)[None]; mixc = lambda A, B, k: A + (B - A) * np.clip(k, 0, 1)[:, None]
    c_cloth = mixc(col(.030, .030, .033), col(.052, .051, .053), rip * .5 + .35 * worn * high); c_lea = mixc(col(.034, .0265, .0215), col(.082, .063, .048), touch * worn * (.45 + .7 * high)); c_lea = mixc(c_lea, col(.026, .0235, .022), mask(d["touch"]) * .75); c_lea = mixc(c_lea, col(.021, .017, .014), crease * .8 + cav * .5); c_lea *= (1 + .10 * (who - .5))[:, None]
    scr = np.clip(fbm(p * [3.0, 1, .35], 3.0, 3, 21, True) * 2.6 - 1.55, 0, 1); knock = np.clip(high * 1.2 * worn + scr * .8 * worn, 0, 1) * rubber; c_rub = mixc(col(.0165, .0165, .0175), col(.066, .064, .061), knock); c_band = mixc(col(.022, .022, .024), col(.045, .044, .043), .5 * worn); c_skin = mixc(col(.33, .185, .125), col(.25, .12, .08), .5 + .6 * mid)
    A = c_cloth * cloth[:, None] + c_lea * lea[:, None] + c_rub * rubber[:, None] + c_band * band[:, None] + c_skin * skin[:, None]; A /= np.maximum(cloth + lea + rubber + band + skin, 1e-6)[:, None]
    A = mixc(A, np.where((lea > .5)[:, None], col(.150, .125, .095), col(.080, .078, .074)), row * .95)
    dust = np.clip(cav * .55 + .5 * np.clip(lump * 1.6 - .25, 0, 1) + .25 * np.clip(mid * 1.4 - .3, 0, 1), 0, 1) * (1 - skin); A = mixc(A, col(.098, .083, .066), dust * np.where(rubber > .5, .18, .20))
    stain = np.clip(fbm(p, 17, 4, 31) * 2.4 - .75, 0, 1); A *= (1 - .38 * stain * (1 - skin))[:, None]
    mark = np.clip(.5 - GL.rbox(z - 14.5, x + 12.0, 2.1, 9.0, 1.6) / .16, 0, 1) * tab; pull = np.clip(.5 - (np.abs(x + 26.2) - 1.0) / .16, 0, 1) * tab * 0; acc_m = np.maximum(mark, pull); hh += .28 * acc_m; A = mixc(A, col(.86, .86, .86) * (1 - .35 * np.clip(worn * high + scr, 0, 1))[:, None], acc_m)      # the player's colour on the wrist strap
    rough = cloth * .84 + lea * (.74 - .13 * touch * worn * high + .08 * crease + .08 * mask(d["touch"])) + rubber * (.44 + .20 * knock) + band * .80 + skin * .48; rough /= np.maximum(cloth + lea + rubber + band + skin, 1e-6); rough = rough * (1 - row) + .72 * row; rough = rough * (1 - acc_m) + .50 * acc_m; rough += .10 * dust + .05 * fine
    low = T.blur(hh, 11.0); ao = 1 - .75 * smooth((low - hh) / 1.1); ao *= 1 - .35 * crease
    g = np.einsum("nki,ni->nk", G[T.tri], T.slope(hh)); hi = unit(n0 - g); nt = to_tangent(T, hi, frames("fp_glove", uv)); save("fp_glove", T, np.c_[A, acc_m], nt, np.c_[ao, rough, 0 * ao]); print(f"glove done in {time.time() - t0:.0f} s, steepest 1 % of the slopes {np.percentile(np.linalg.norm(g, axis=1), 99):.2f}")


# ---- the sleeve ----
def sleeve():
    t0 = time.time(); X = SL.load(); nv, nu = X.shape[:2]; L = np.load(f"{WORK}/layout.npz"); q = L["suv"]; uv = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); T = Texels(uv); u = (T.x + .5) / RES; v = ((T.y + .5) / RES * 1.06 - .06); row = np.clip(v, 0, 1) * (nv - 1)
    pad = np.concatenate([X[:, -6:], X, X[:, :6]], 1); at = lambda r, c: np.stack([ndi.map_coordinates(pad[..., k], [np.clip(r, 0, nv - 1), c + 6], order=3, mode="nearest", prefilter=True) for k in range(3)], 1)
    c = u * nu; p = at(row, c); e = .35; du = (at(row, c + e) - at(row, c - e)) / (2 * e); dv = (at(row + e, c) - at(row - e, c)) / (2 * e); n0 = unit(np.cross(du, dv)); n0 *= np.sign((n0 * (p * [1, 1, 0])).sum(1).mean())
    r0 = SL.rest_radius(SL.Z0 + np.clip(v, 0, 1) * (SL.Z1 - SL.Z0)); S = u * 2 * np.pi * 52.0; Z = v * (SL.Z1 - SL.Z0) * 1.125; W = np.stack([np.cos(u * 2 * np.pi) * r0, np.sin(u * 2 * np.pi) * r0, Z], 1)          # W: the cloth laid out as a round tube, for noise without a seam
    P3 = p; G = None; sx, sy = np.linalg.norm(du, axis=1) * nu / RES, np.linalg.norm(dv, axis=1) * (nv - 1) * 1.06 / RES; scale = 1 / np.sqrt(sx * sy + 1e-9); print(f"sleeve: {T.n / 1e6:.2f} million texels, {np.median(scale):.1f} per mm, {time.time() - t0:.0f} s")
    rad = np.linalg.norm(p[:, :2], axis=1); fold = T.blur(rad, 6) - T.blur(rad, 46); lump = fbm(W, 60, 4, 1); mid = fbm(W, 15, 4, 2); fine = fbm(W, 3.2, 3, 3); du_ = lambda k: (u - k + .5) % 1 - .5; hem = Z
    # folds: sharper along their backs, small ones that run slanted between them
    hh = .22 * np.clip(fold, -3, 3); sm = fbm(W * [1, 1, 1.9], 17, 3, 7, True); w = smooth((Z - 24) / 14); hh += w * (.75 * smooth((sm - .22) / .55) * (.45 + .55 * np.clip(lump + .5, 0, 1))); hh += w * .30 * fbm(W * [1, 1, 1.6], 8, 3, 9) + .18 * mid
    gather = smooth((Z - 19) / 3) * smooth((44 - Z) / 22); hh += gather * .75 * np.sin((S + 3.5 * mid + 2 * lump) * 2 * np.pi / 8.6) * (.5 + .5 * fbm(W, 12, 2, 5))                     # gathers where the wide sleeve is sewn into the cuff
    # --- cuff, seams, patch
    d_hem = Z - 19.0; hh += .55 * smooth(-d_hem / 1.0) - .5 * groove(d_hem, .2, .5) - .3 * smooth(-Z / 2.0 + .4)
    seam = lambda k: du_(k) * nu * np.linalg.norm(du, axis=1); s1, s2 = seam(.06), seam(.60); far = np.full(T.n, 99.0)
    for q_ in (s1, s2): hh += .50 * smooth((q_ + 4.2) / .9) * smooth((4.2 - q_) / .9) * (Z > 19) - .35 * groove(q_, 4.5, .35) * (Z > 19)
    tabx, tabw = seam(.36), 24.0; d_tab = np.where(Z < 60, GL.rbox(tabx, Z - 9.6, tabw, 7.2, 3.0), far); hh += 1.0 * smooth(-d_tab / .9) - .4 * groove(d_tab, .25, .4)                                                             # flap of the cuff with a press stud
    stud = np.hypot(seam(.445), Z - 9.6); on = stud < 60; hh += np.where(on, .9 * smooth((5.6 - stud) / 1.2) - .55 * smooth((3.4 - stud) / 1.0) + .25 * smooth((1.6 - stud) / .8), 0)
    el = GL.rbox(seam(.30), Z - 268 * 1.0, 47, 68, 26); hh += .55 * smooth(-el / 1.0) - .4 * groove(el, .25, .4); quilt = np.minimum(np.abs((S * .7 + Z * .7) % 17 - 8.5), 99); hh -= .22 * np.exp(-(quilt / .8) ** 2) * (el < -6)
    rowh = np.zeros(T.n); rowc = np.zeros(T.n)
    for d, lev, m, k in ((d_hem, -1.6, d_tab > .6, 1), (d_hem, -4.4, d_tab > .6, 2), (Z, 2.6, d_tab > .6, 3), (s1, 2.2, Z > 20, 4), (s1, -2.4, Z > 20, 5), (s2, 2.2, Z > 20, 6), (s2, -2.4, Z > 20, 7), (d_tab, -1.6, stud > 7, 8), (el, -1.8, Z > 100, 9), (el, -4.8, Z > 100, 10)):
        h_, cov = stitches(T, np.where(np.abs(d) < 40, d, 40.0), lev, scale, m, length=3.0, gap=1.1, width=.45, seed=k); hh -= .18 * groove(d, lev, .6) * m; rowh = np.maximum(rowh, h_); rowc = np.maximum(rowc, cov)
    hh += .30 * rowh; rubs = np.clip(fbm(W * [1, 1, .4], 5, 3, 13, True) * 2 - .9, 0, 1)
    # --- colour: dark waxed canvas, lighter where it rubs, dusty in the folds, darker where it got wet and dried again
    low = T.blur(hh, 10); cav = np.clip((low - hh) / .7, 0, 1); high = np.clip((hh - low) / .55, 0, 1); ridge = np.clip(fold / 3.0, 0, 1); valley = np.clip(-fold / 3.5, 0, 1); col = lambda *k: np.array(k)[None]; mixc = lambda A, B, k: A + (B - A) * np.clip(k, 0, 1)[:, None]
    A = mixc(col(.033, .030, .027), col(.047, .042, .037), .5 + .8 * lump); wear = np.clip(ridge * .55 + high * .55 + .55 * smooth((5 - np.abs(Z - 1)) / 5) + .5 * (el < 0) * (.6 + lump), 0, 1) * np.clip(.65 + .7 * mid + .4 * rubs, 0, 1); A = mixc(A, col(.090, .080, .069), wear * .75)
    A = mixc(A, col(.024, .021, .018), valley * .45 + cav * .45); dust = np.clip(fbm(W, 34, 4, 17) * 2.1 - .35, 0, 1); A = mixc(A, col(.084, .071, .054), dust * .34); stain = np.clip(fbm(W, 42, 4, 23) * 2.6 - .7, 0, 1); rim = groove(stain, .16, .10); A *= (1 - .42 * stain - .10 * rim)[:, None]
    A *= (1 + .16 * fine)[:, None]; A = mixc(A, col(.030, .027, .025), (el < 0) * .35); A = mixc(A, col(.135, .118, .092), rowc * .9); metal = np.clip((5.4 - stud) / .4, 0, 1) * on; A = mixc(A, col(.38, .36, .32) * (.7 + .3 * high)[:, None], metal)
    pipe = np.clip(.5 - (np.abs(d_tab + 3.4) - .55) / .2, 0, 1) * 0; rough = .88 - .10 * wear + .05 * dust - .08 * stain; rough = rough * (1 - metal) + (.42 + .2 * dust) * metal; ao = 1 - .70 * smooth((T.blur(hh, 14) - hh) / 1.5); ao *= 1 - .30 * valley
    g2 = T.slope(hh); gu = du * nu / RES; gv = dv * (nv - 1) * 1.06 / RES; a, b, d_ = (gu * gu).sum(1), (gu * gv).sum(1), (gv * gv).sum(1); det = np.maximum(a * d_ - b * b, 1e-9); k1 = (g2[:, 0] * d_ - g2[:, 1] * b) / det; k2 = (g2[:, 1] * a - g2[:, 0] * b) / det; g = gu * k1[:, None] + gv * k2[:, None]
    hi = unit(n0 - g); hi[v < 0] = unit(T.mix(frames("fp_sleeve", uv)[0]))[v < 0]; nt = to_tangent(T, hi, frames("fp_sleeve", uv)); save("fp_sleeve", T, np.c_[A, pipe], nt, np.c_[ao, rough, metal]); print(f"sleeve done in {time.time() - t0:.0f} s, steepest 1 % of the slopes {np.percentile(np.linalg.norm(g, axis=1), 99):.2f}")


if __name__ == "__main__":
    want = sys.argv[1:] or ["glove", "sleeve"]
    for k in want: {"glove": glove, "sleeve": sleeve}[k]()
