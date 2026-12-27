"""Black Friday - turns the drawn sheets into the textures of the base person (called by base_bake.py).
normal   fine cloth normal bent by the drawn relief, written in the tangent frame of the game mesh exactly as shaders/material.glsl reads it
albedo   nearly white cloth and leather with wear, dirt and thread, so that a material tint gives the colour; alpha = where the instance tint applies (cloth yes, belt, buckle, laces no); skin and eyes in full colour
orm      occlusion of the fine cloth + of the relief, roughness, metal
"""
import os, sys, time
import numpy as np, numba as nb, cv2
from PIL import Image
import base_sheet as B, base_paint as P, base_build as BB
from base_sheet import smooth, clip01, noise2
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "base_src"); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex"); TMP = os.path.join(ROOT, "build", "scratch", "char_base", "bake")
SHEETS = {"cloth": ("trousers", "shirt"), "ext": ("glove", "boot", "sole", "face", "eye", "hood")}; NAME = {"cloth": "chr_cloth", "ext": "chr_gear"}
G = lambda a, sig: cv2.GaussianBlur(a, (0, 0), sig) if sig > .3 else a


@nb.njit(cache=True)
def _frames(uv, N_, T_, S_, N, tol):
    """Normal, tangent and handedness of the game mesh at every texel."""
    out = np.zeros((N, N, 7), np.float32); best = np.full((N, N), 1e9, np.float32)
    for t in range(len(uv)):
        a, b, c = uv[t, 0], uv[t, 1], uv[t, 2]; D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-9: continue
        x0, x1 = min(a[0], b[0], c[0]) - tol, max(a[0], b[0], c[0]) + tol; y0, y1 = min(a[1], b[1], c[1]) - tol, max(a[1], b[1], c[1]) + tol; h0 = abs(D) / (np.hypot(c[0] - b[0], c[1] - b[1]) + 1e-9); h1 = abs(D) / (np.hypot(c[0] - a[0], c[1] - a[1]) + 1e-9); h2 = abs(D) / (np.hypot(b[0] - a[0], b[1] - a[1]) + 1e-9)
        for y in range(max(0, int(y0)), min(N, int(y1) + 1)):
            for x in range(max(0, int(x0)), min(N, int(x1) + 1)):
                px, py = x + .5 - a[0], y + .5 - a[1]; v = (px * (c[1] - a[1]) - (c[0] - a[0]) * py) / D; w = ((b[0] - a[0]) * py - px * (b[1] - a[1])) / D; u = 1 - v - w; o = max(-u * h0, -v * h1, -w * h2, 0.)
                if o < tol and o < best[y, x]:
                    best[y, x] = o; u, v, w = max(u, 0.), max(v, 0.), max(w, 0.); q = u + v + w; u, v, w = u / q, v / q, w / q
                    for k in range(3): out[y, x, k] = N_[t, 0, k] * u + N_[t, 1, k] * v + N_[t, 2, k] * w; out[y, x, 3 + k] = T_[t, 0, k] * u + T_[t, 1, k] * v + T_[t, 2, k] * w
                    out[y, x, 6] = S_[t, 0]
    return out


@nb.njit(parallel=True, cache=True, fastmath=True)
def _compose(Ns, H, qi, M, F, lim):
    """Tangent space normal of (fine normal + relief), and the slope of the relief."""
    n = H.shape[0]; out = np.zeros((n, n, 3), np.float32)
    for y in nb.prange(n):
        ya, yb = max(y - 1, 0), min(y + 1, n - 1)
        for x in range(n):
            q = qi[y, x]
            if q < 0: out[y, x, 2] = 1; continue
            xa, xb = max(x - 1, 0), min(x + 1, n - 1); hx, hy = (H[y, xb] - H[y, xa]) / (xb - xa), (H[yb, x] - H[ya, x]) / (yb - ya); a, b, c = Ns[y, x, 0], Ns[y, x, 1], Ns[y, x, 2]; l = np.sqrt(a * a + b * b + c * c) + 1e-9; a /= l; b /= l; c /= l
            g0, g1, g2 = M[q, 0, 0] * hx + M[q, 0, 1] * hy, M[q, 1, 0] * hx + M[q, 1, 1] * hy, M[q, 2, 0] * hx + M[q, 2, 1] * hy; d = g0 * a + g1 * b + g2 * c; g0 -= d * a; g1 -= d * b; g2 -= d * c; gl = np.sqrt(g0 * g0 + g1 * g1 + g2 * g2)
            if gl > lim: g0 *= lim / gl; g1 *= lim / gl; g2 *= lim / gl
            a -= g0; b -= g1; c -= g2; l = np.sqrt(a * a + b * b + c * c) + 1e-9; a /= l; b /= l; c /= l
            n0, n1, n2, t0, t1, t2, s = F[y, x, 0], F[y, x, 1], F[y, x, 2], F[y, x, 3], F[y, x, 4], F[y, x, 5], F[y, x, 6]; l = np.sqrt(n0 * n0 + n1 * n1 + n2 * n2) + 1e-9; n0 /= l; n1 /= l; n2 /= l; d = t0 * n0 + t1 * n1 + t2 * n2; t0 -= d * n0; t1 -= d * n1; t2 -= d * n2; l = np.sqrt(t0 * t0 + t1 * t1 + t2 * t2) + 1e-9; t0 /= l; t1 /= l; t2 /= l
            b0, b1, b2 = (n1 * t2 - n2 * t1) * s, (n2 * t0 - n0 * t2) * s, (n0 * t1 - n1 * t0) * s; out[y, x, 0] = a * t0 + b * t1 + c * t2; out[y, x, 1] = a * b0 + b * b1 + c * b2; out[y, x, 2] = max(a * n0 + b * n1 + c * n2, .02)
    return out


@nb.njit(parallel=True, cache=True, fastmath=True)
def _curv(Ns, qi, M, st):
    """Bend of the cloth (1/m): > 0 on ridges, < 0 in valleys."""
    n = Ns.shape[0]; out = np.zeros((n, n), np.float32)
    for y in nb.prange(st, n - st):
        for x in range(st, n - st):
            q = qi[y, x]
            if q < 0 or qi[y, x - st] < 0 or qi[y, x + st] < 0 or qi[y - st, x] < 0 or qi[y + st, x] < 0: continue
            v = 0.
            for k in range(3): v += (Ns[y, x + st, k] - Ns[y, x - st, k]) * M[q, k, 0] + (Ns[y + st, x, k] - Ns[y - st, x, k]) * M[q, k, 1]
            out[y, x] = v / (2 * st)
    return out


def jac(s):
    """Per quad: turns a height slope per texel into a slope in space (3 x 2)."""
    out = []
    for n in s.names:
        p = s.parts[n]; X = p["d"]["P"].astype(float)[p["d"]["Q"]]; U = p["uv"]; x, u = X - X.mean(1, keepdims=True), U - U.mean(1, keepdims=True); S = np.einsum("qki,qkj->qij", u, u); S += np.eye(2) * 1e-6 * (np.trace(S, axis1=1, axis2=2)[:, None, None] + 1e-9); A = np.einsum("qki,qkj->qij", x, u) @ np.linalg.inv(S); E = np.einsum("qki,qkj->qij", A, A); E += np.eye(2) * 1e-9 * 1e-3; out.append(A @ np.linalg.inv(E))
    return np.concatenate(out)


def gq(s):
    """Quad index over the whole sheet."""
    o = np.zeros(len(s.names) + 1, int)
    q = s.qi.copy()
    for k, n in enumerate(s.names): q[(s.part == k) & (q >= 0)] += s.parts[n]["q0"]
    return q


def bake(which, N=4096, out=2048):
    os.makedirs(TEX, exist_ok=True); fr = np.load(f"{SRC}/frames.npz"); ao_ = np.load(f"{SRC}/ao.npz") if os.path.exists(f"{SRC}/ao.npz") else {}
    for a in which:
        t = time.time(); s = B.Sheet(SHEETS[a], N); s.h = np.load(f"{TMP}/{a}_h.npy"); s.big = np.load(f"{TMP}/{a}_big.npy"); mk = np.load(f"{TMP}/{a}_masks.npz"); s.mask = {k: mk[k].astype(np.float32) / 255 for k in mk.files}
        F = None
        for k, n in enumerate(s.names):
            u = fr[f"{n}_uv"].astype(float); f = _frames(np.stack([u[..., 0] * N, (1 - u[..., 1]) * N], -1), fr[f"{n}_N"].astype(np.float64), fr[f"{n}_T"].astype(np.float64), fr[f"{n}_S"].astype(np.float64), N, 6.); m = (s.part == k)[..., None]; F = np.where(m, f, F if F is not None else 0).astype(np.float32); del f
        Ns = s.sample(lambda n: BB.data(n)["NX"], fill=False); ao = s.sample(lambda n: ao_[n] if n in ao_ else np.ones(len(BB.data(n)["X"]), np.float32))[..., 0]; pos = s.sample(lambda n: BB.data(n)["X"]); M = jac(s); q = gq(s); print(f"  {a}: frames and fine surface {time.time() - t:.0f} s", flush=True)
        ctx = dict(s=s, N=N, ao=ao, pos=pos, curv=s.fill(_curv(Ns, q, M, 6)), H=s.h + s.big); relief = globals()[f"relief_{a}"](ctx); H = s.fill(ctx["H"] + relief); ctx["H"] = H; n_ = _compose(Ns, H, q, M, F, 2.2); del Ns, F
        n_ = s.fill(n_); n_ = cv2.resize(n_, (out, out), interpolation=cv2.INTER_AREA); n_ /= np.linalg.norm(n_, axis=2, keepdims=True) + 1e-9; Image.fromarray(np.round(n_ * 127.5 + 127.5).clip(0, 255).astype(np.uint8)).save(f"{TEX}/{NAME[a]}_n.png")
        m = s.mm[s.mm > 0].mean(); d1 = H - G(H, .0018 / m); d2 = H - G(H, .0060 / m); ctx["ridge"] = clip01(d1 / .0006); ctx["pit"] = clip01(-d1 / .0008); ao = ao * (1 - .45 * clip01(-d1 / .0012)) * (1 - .30 * clip01(-d2 / .0035)); ctx["ao"] = ao; col, alpha, rough, metal, ao = globals()[f"color_{a}"](ctx)
        fin = lambda x: cv2.resize(s.fill(x.astype(np.float32)), (out, out), interpolation=cv2.INTER_AREA); c = np.stack([fin(col[..., k]) for k in range(3)], -1); c = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); img = np.concatenate([c, fin(alpha)[..., None]], -1); Image.fromarray(np.round(img.clip(0, 1) * 255).astype(np.uint8)).save(f"{TEX}/{NAME[a]}_a.png"); Image.fromarray(np.round(np.stack([fin(ao), fin(rough), fin(metal)], -1).clip(0, 1) * 255).astype(np.uint8)).save(f"{TEX}/{NAME[a]}_orm.png")
        print(f"{a}: textures written, {time.time() - t:.0f} s", flush=True)


def spots(s, seed, scale, part_fn=None):
    """Smooth noise that runs through all islands without seams (made on the fine points in space)."""
    import base_cloth as C
    return s.sample(lambda n: C.smooth_noise(BB.data(n)["X"].astype(float), seed, scale).astype(np.float32))[..., 0]


# ================================================================ cloth sheet
def relief_cloth(c):
    s, N = c["s"], c["N"]; m = s.parts["trousers"]["m"]; soft = 1 - .85 * clip01(sum(s.mask[k] for k in ("belt", "buckle", "button", "loop") if k in s.mask)); r = np.zeros((N, N), np.float32)
    for sc, am, sd in ((.034, .00026, 1), (.016, .00017, 2), (.0075, .00009, 3)): n = noise2(N, sc / m, sd); n2 = noise2(N, sc * 1.4 / m, sd + 20); r += am * (1 - np.abs(n) * 1.6).clip(-1, 1) * (.55 + .45 * n2)
    r *= soft; r += .000035 * noise2(N, 2.2, 9); s_ = s.mask.get("belt", 0 * r); yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); return r + s_ * .00018 * np.sin((xx * .8 + yy) * m / .0016 * 6.283)


def color_cloth(c):
    s, N, pos, H = c["s"], c["N"], c["pos"], c["H"]; M = lambda k: s.mask.get(k, np.zeros((N, N), np.float32)); z = pos[..., 2]; y = pos[..., 1]; m = s.parts["trousers"]["m"]; tr = s.part == 0; tr = s.fill(tr.astype(np.float32)) > .5
    n1, n2, n3 = spots(s, 1, .16), spots(s, 2, .05), noise2(N, 5, 5, 3); fine = noise2(N, 2.0, 6); v = .80 + .035 * n1 + .025 * n2 + .020 * n3 + .018 * fine
    wear = clip01(c["ridge"] * (.55 + .45 * n2) * .9) ; fold = clip01(c["curv"] / 160.); valley = clip01(-c["curv"] / 190.); v = v * (1 + .10 * wear + .085 * fold * (.7 + .3 * n3)) * (1 - .13 * valley) * (1 - .16 * c["pit"])
    v = v * (1 + .05 * M("patch"))
    # rubbed and dirty places
    knee = np.exp(-((z - .515) / .085) ** 2) * clip01(y / .05) * tr; hem = clip01((.40 - z) / .14) * tr; seat = np.exp(-((z - .90) / .07) ** 2) * clip01(-y / .08) * tr; blot = clip01(.5 + .9 * n2 + .5 * n3); dirt = clip01(.55 * knee * blot + .75 * hem * clip01(.35 + .8 * n2 + .5 * n3) + .25 * seat * blot + .12 * clip01(n1 - .5)); cuff = np.where(tr, 0, clip01((np.abs(pos[..., 0]) - .50) / .06)); dirt = clip01(dirt + .30 * cuff * blot)
    col = np.stack([v, v, v], -1); dc = np.array((.60, .52, .42)); col = col * (1 - .42 * dirt[..., None]) + dc * .42 * dirt[..., None] * v[..., None] * .82
    alpha = np.ones((N, N), np.float32); rough = .93 - .03 * wear + .03 * dirt; metal = np.zeros((N, N), np.float32)
    def put(k, val, ro, al, me=0., tone=(1, 1, 1)):
        nonlocal col, alpha, rough, metal
        w = M(k); g = (val * (1 + .06 * n3 + .05 * fine) * (1 + .35 * c["ridge"]) * (1 - .30 * c["pit"]))[..., None] * np.array(tone); col = col * (1 - w[..., None]) + g * w[..., None]; alpha = alpha * (1 - w) + al * w; rough = rough * (1 - w) + ro * w; metal = metal * (1 - w) + me * w
    put("velcro", .52, .97, 1.); put("belt", .30, .82, 0., tone=(1, .98, .93)); put("loop", .80, .92, 1.); put("buckle", .85, .40, 0., me=.85, tone=(.66, .76, 1)); put("button", .42, .45, .4); st = M("stitch") * .75; col = col * (1 - st[..., None]) + (.92 * (1 + .1 * fine))[..., None] * st[..., None]
    return col.clip(0, 1), alpha, rough, metal, c["ao"]


# ================================================================ head, hands and feet sheet
def relief_ext(c):
    s, N = c["s"], c["N"]; part = {n: s.fill((s.part == k).astype(np.float32)) > .5 for k, n in enumerate(s.names)}; c["is"] = part; M = lambda k: s.mask.get(k, np.zeros((N, N), np.float32)); r = np.zeros((N, N), np.float32); mg, mh = s.parts["glove"]["m"], s.parts["hood"]["m"]
    lea = clip01(M("leather") + part["boot"] * (1 - M("nylon")) * (1 - M("lace")) * (1 - M("metal"))); r += lea * (.00016 * noise2(N, .0060 / mg, 11, 2) + .00007 * noise2(N, .0016 / mg, 12))
    kn = part["hood"] + part["glove"] * (1 - M("leather")) * (1 - M("rubber")) * (1 - M("strap")); r += kn * (.00012 * noise2(N, .010 / mh, 13, 2)); r += part["hood"] * .00022 * noise2(N, .030 / mh, 14)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); web = np.sin((xx + yy) * mg / .0011 * 6.283) * np.sin((xx - yy) * mg / .0022 * 6.283); r += (M("strap") + M("nylon")) * .00009 * web; r += M("rubber") * .00003 * noise2(N, 2.0, 15); r += part["sole"] * .00008 * noise2(N, 4.0, 16)
    c["skin"], h = photo(c); r += h; return r


def take(img, x, y, order=1):
    from scipy.ndimage import map_coordinates
    return map_coordinates(img, [y, x], order=order, mode="reflect")


BROWS = [[(24, 238), (40, 165), (120, 112), (230, 150), (330, 196), (430, 232), (486, 262), (440, 284), (330, 270), (230, 262), (160, 236), (100, 232), (60, 262)], [(744, 276), (820, 212), (920, 158), (1010, 128), (1085, 98), (1160, 140), (1196, 206), (1172, 262), (1090, 232), (1040, 236), (960, 254), (860, 270), (780, 292)]]          # in the portrait, pixels


def even(img, bad):
    """Takes the light out of the portrait (it came from one side), so that only the colour of the skin is left. The brows stay as dark as they are. bad = 1 where the picture was filled in."""
    lw = np.array((.3, .59, .11), np.float32); br = np.zeros(img.shape[:2], np.uint8); [cv2.fillPoly(br, [np.array(p)], 1) for p in BROWS]; w = (1 - G(br.astype(np.float32), 5)) * (1 - .85 * bad) + 1e-3; lo = lambda A, sg: G(A * w, sg) / G(w, sg)
    l = np.maximum(img @ lw, 3e-3); L = np.log(l); s1 = lo(L, 120); s2 = lo(L - s1, 30); k = np.exp(-(s1 - s1.mean()) - .86 * (s2 - s2.mean())); c = img / l[..., None]; cl = np.stack([lo(c[..., i], 30) for i in range(3)], -1); cm = np.array([(cl[..., i] * w)[300:560].sum() / w[300:560].sum() for i in range(3)], np.float32)
    d = smooth(clip01((np.log(k) - .25) / 1.3))[..., None]; c = c * (cl * (1 - d) + (.75 * cm + .25 * cl) * d) / cl; return (l * k)[..., None] * c / np.maximum(c @ lw, 1e-3)[..., None]


def photo(c):
    """Skin around the eyes from the generated portrait, bent onto the modelled lids. Shading is mostly removed. Returns linear colour and a pore height map."""
    import base_head as HD
    from scipy.interpolate import RBFInterpolator
    s, N = c["s"], c["N"]; im = np.asarray(Image.open(f"{SRC}/face_photo.png").convert("RGB")).astype(np.float32) / 255; im = np.where(im <= .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4); hh, ww = im.shape[:2]
    # landmarks: aperture parameter t (0 outer corner, .25 top, .5 inner corner, .75 bottom) -> pixel, viewer's left eye = the person's right eye = +x
    A = [(0., 146, 316), (.07, 180, 301), (.14, 224, 285), (.25, 278, 275), (.36, 334, 277), (.43, 382, 299), (.5, 436, 345), (.60, 398, 336), (.68, 340, 344), (.75, 284, 355), (.83, 236, 354), (.91, 190, 337)]; Z = [(0., 1064, 336), (.07, 1022, 297), (.14, 978, 274), (.25, 926, 264), (.36, 868, 268), (.43, 830, 296), (.5, 784, 345), (.60, 824, 344), (.68, 868, 359), (.75, 922, 369), (.83, 974, 366), (.91, 1022, 348)]
    src, dst = [], []
    for sg, L in ((1, A), (-1, Z)):
        for t, px, py in L: x, z = HD.aperture(t); src.append((sg * float(x), float(z))); dst.append((px, py))
    # everything else at the photo's own scale: .1005 mm per pixel
    for x, v in [(sx * x_, v_) for sx in (1, -1) for x_, v_ in ((15, 15), (32, 15), (32, 27), (50, 15), (60, 27), (60, 0), (60, -20), (34, -20), (34, -28), (16, -12))] + [(0, 27), (0, 14), (0, 0), (0, -20), (0, -34)]: src.append((x / 1000, HD.EYE[2] + v / 1000)); dst.append((606 - x / .1005, 309 - v / .1005))
    f = RBFInterpolator(np.array(src) * 1000, np.array(dst, float), kernel="thin_plate_spline", smoothing=.5); isf = c["is"]["face"]; ys, xs = np.nonzero(isf); p = c["pos"][ys, xs]; gx, gz = np.meshgrid(np.linspace(-.066, .066, 265), np.linspace(1.650, 1.722, 145)); g = f(np.stack([gx.reshape(-1), gz.reshape(-1)], 1) * 1000).reshape(145, 265, 2).astype(np.float32); u = ((p[:, 0] + .066) / .132 * 264).astype(np.float32); v = ((p[:, 2] - 1.650) / .072 * 144).astype(np.float32); mp = np.stack([take(g[..., k_], u, v) for k_ in (0, 1)], 1)
    # hat, background and the photo's own eyes are not skin: fill them from their surroundings
    lum = im @ np.array((.30, .59, .11), np.float32); yy, xx = np.mgrid[0:hh, 0:ww]; hat = np.zeros((hh, ww), np.uint8); cv2.fillPoly(hat, [np.array([(0, 0), (1215, 0), (1215, 330), (1196, 250), (1160, 175), (1100, 118), (1010, 82), (900, 62), (608, 44), (400, 62), (250, 86), (140, 118), (70, 168), (30, 260), (14, 400), (0, 420)])], 1); hat = cv2.dilate(hat, np.ones((13, 13), np.uint8)); hat[:, :16] = 1; hat[:, 1200:] = 1
    eye = np.zeros((hh, ww), np.uint8); cv2.fillPoly(eye, [np.array([(a, b) for _, a, b in A])], 1); cv2.fillPoly(eye, [np.array([(a, b) for _, a, b in Z])], 1); bad = (hat | eye).astype(np.float32); ok = 1 - bad; img = im.copy()
    fill = np.zeros_like(im); wsum = np.zeros((hh, ww), np.float32)
    for sg in (6, 14, 34, 80): w = G(ok, sg); f_ = G(im * ok[..., None], sg) / np.maximum(w, 1e-4)[..., None]; g_ = clip01(w * 6) * (1 - wsum); fill += f_ * g_[..., None]; wsum += g_
    rs = np.random.RandomState(4); img = np.where(bad[..., None] > 0, fill / np.maximum(wsum, 1e-3)[..., None] * (1 + .04 * G(rs.randn(hh, ww).astype(np.float32), 1.2)[..., None] * 3), im); l = img @ np.array((.30, .59, .11), np.float32); flat = even(img, cv2.dilate(bad.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(np.float32)); hi = np.percentile(flat @ np.array((.3, .59, .11), np.float32), 98.5); fl = flat @ np.array((.3, .59, .11), np.float32); flat *= (np.minimum(fl, hi + .35 * (fl - hi)) / np.maximum(fl, 1e-4))[..., None]
    want = np.array((.40, .235, .165), np.float32); mean = flat[200:640, 60:1150].reshape(-1, 3).mean(0); flat = flat * (want / mean); l = np.log(np.maximum(img @ np.array((.3, .59, .11), np.float32), 1e-3)); hair = clip01((np.log(.30) - G(l - np.log(max(float(np.median(l)), 1e-3)), 3)) / .5 + 1.2); pore = (l - G(l, 5)).clip(-.25, .25) * (1 - .8 * hair); w = .12; col = np.zeros((N, N, 3), np.float32); hgt = np.zeros((N, N), np.float32); rm = lambda a: take(a, mp[:, 0], mp[:, 1], 2); col[ys, xs] = np.stack([rm(flat[..., k_]) for k_ in range(3)], -1); hgt[ys, xs] = rm(pore) * .00012
    # a line of lashes along the edge of the upper lid
    t = np.linspace(0, .5, 60); ax_, az_ = HD.aperture(t); o = np.argsort(ax_); X, Z = np.abs(p[:, 0]), p[:, 2]; d = Z - np.interp(X, ax_[o], az_[o]); side = smooth(clip01((X - (ax_.min() - .0030)) / .0050)) * smooth(clip01(((ax_.max() + .0045) - X) / .0060))
    lash = np.exp(-((d - .0003) / .00060) ** 2) * side * clip01(.75 + .35 * noise2(N, 2.5, 79)[ys, xs]); col[ys, xs] *= (1 - .75 * lash)[:, None]
    # the edge of the lids and the inner corner: moist and pink in front, dark red where it meets the eye
    ring = lambda o: HD.inside(np.stack([X, Z], 1), np.stack(HD.aperture(np.linspace(0, 1, 160, endpoint=False), o), 1)).astype(np.float32); wet = ring(.0001); deep = ((ring(-.00015) + ring(-.00035) + ring(-.00055)) / 3)[:, None]; red = np.array((.30, .145, .112), np.float32) * (1 - deep) + np.array((.085, .026, .021), np.float32) * deep
    col[ys, xs] = col[ys, xs] * (1 - .85 * wet[:, None]) + red * (1 + .10 * noise2(N, 3, 80)[ys, xs])[:, None] * .85 * wet[:, None]; hgt[ys, xs] *= 1 - wet
    return col.clip(0, 1), hgt


def eye_paint(c):
    """Iris, pupil and white of the eye, painted by distance from the optical axis (front view)."""
    import base_head as HD
    s, N, p = c["s"], c["N"], c["pos"]; ex, _, ez = HD.EYE; dx, dz = p[..., 0] - ex - .0006, p[..., 2] - ez; r = np.sqrt(dx * dx + dz * dz); a = np.arctan2(dz, dx); m = c["is"]["eye"]; rs = np.random.RandomState(8); f = sum(np.cos(a * k + rs.uniform(0, 6.28)) * rs.uniform(.4, 1) for k in (7, 13, 23, 37, 53, 71)) / 3.; f2 = sum(np.cos(a * k + rs.uniform(0, 6.28) + r * 900) * rs.uniform(.4, 1) for k in (19, 31, 61)) / 2.
    R, Pp = .00590, .00215; ir = np.clip((r - Pp) / (R - Pp), 0, 1); iris = np.stack([.155 - .070 * ir, .115 - .035 * ir, .058 + .010 * ir], -1) * (1 + .30 * f + .22 * f2)[..., None]; iris *= (1 - .80 * smooth(clip01((ir - .74) / .26)))[..., None]; iris *= (1 - .35 * smooth(clip01((.22 - ir) / .22)))[..., None]; pup = smooth(clip01((Pp + .00018 - r) / .00030)); iris = iris * (1 - pup[..., None]) + .004 * pup[..., None]
    side = clip01((np.abs(dx) - .0062) / .0080); vein = clip01(1 - np.abs(noise2(N, 60, 31, 2)) * 9) * clip01(.3 + side); w = np.array((.40, .362, .330))[None, None] * (1 - .20 * side)[..., None]; w = w * (1 - np.array((.10, .42, .42)) * (.45 * vein + .22 * side)[..., None]); e = smooth(clip01((r - R + .00030) / .00055)); col = iris * (1 - e[..., None]) + w * e[..., None]; col = col * (1 - .55 * smooth(clip01((dz + .0004) / .0046)))[..., None];          # last: shadow of the upper lid and the lashes, else the look is startled
    rough = .07 + .10 * e; return col.astype(np.float32), rough.astype(np.float32), m


def color_ext(c):
    s, N, pos = c["s"], c["N"], c["pos"]; M = lambda k: s.mask.get(k, np.zeros((N, N), np.float32)); part = c["is"]; n1, n2 = spots(s, 3, .06), spots(s, 4, .022); n3, fine = noise2(N, 7, 25, 3), noise2(N, 2.0, 26); rid, pit = c["ridge"], c["pit"]; v = np.full((N, N), .78, np.float32); rough = np.full((N, N), .93, np.float32); metal = np.zeros((N, N), np.float32); alpha = np.ones((N, N), np.float32); tone = np.ones((N, N, 3), np.float32); fold = clip01(c["curv"] / 260.); valley = clip01(-c["curv"] / 260.)
    # balaclava: knit with a little lint
    h = part["hood"]; lint = clip01(noise2(N, 3.2, 27) * 2.2 - 3.6); v = np.where(h, .76 * (1 + .05 * n1 + .05 * n3 + .035 * fine) * (1 + .10 * fold + .10 * rid) * (1 - .14 * valley - .18 * pit) + .16 * lint, v); z = pos[..., 2]; mouth = np.exp(-((z - 1.612) / .018) ** 2 - (pos[..., 0] / .028) ** 2) * (pos[..., 1] > .03); v = np.where(h, v * (1 - .06 * mouth), v)
    # gloves
    g = part["glove"]; v = np.where(g, .74 * (1 + .06 * n2 + .05 * n3 + .03 * fine) * (1 + .16 * rid) * (1 - .22 * pit), v); w = M("leather") * g; v = v * (1 - w) + w * .60 * (1 + .10 * n2 + .06 * n3) * (1 + .10 * rid) * (1 - .30 * pit); rough = rough * (1 - w) + w * (.70 + .08 * n3); w = M("rubber") * g; v = v * (1 - w) + w * .44 * (1 + .55 * rid * clip01(.5 + n2)) * (1 - .3 * pit); rough = rough * (1 - w) + w * (.58 + .05 * n3); w = M("strap") * g; v = v * (1 - w) + w * .62 * (1 + .05 * fine)
    # boots: leather with scuffed toe and heel, oiled creases; nylon panels
    b = part["boot"]; f, l = (pos[..., 0] * 0, 0) if False else (pos[..., 1], pos[..., 0]); scuff = clip01((clip01((.075 - z) / .05) * .9 + clip01((f - .15) / .05) * .5) * clip01(.25 + .8 * n2 + .7 * n3)); lea = .62 * (1 + .10 * n1 + .08 * n3 + .04 * fine) * (1 + .50 * rid * clip01(.6 + .6 * n2)) * (1 - .35 * pit) * (1 + .28 * scuff); v = np.where(b, lea, v); rough = np.where(b, .50 + .10 * n3 * .6 + .20 * scuff + .06 * n2, rough); w = M("nylon") * b; v = v * (1 - w) + w * .58 * (1 + .06 * fine + .05 * n3); rough = rough * (1 - w) + w * .92; w = M("tongue") * b; v = v * (1 - .22 * w); w = M("metal") * b; v = v * (1 - w) + w * .55; rough = rough * (1 - w) + w * .38; metal = np.maximum(metal, w * .85); w = M("hole") * b; v = v * (1 - .85 * w)
    w = M("lace") * b; v = v * (1 - w) + w * .50 * (1 + .45 * M("lace_tw") - .2 * pit); rough = rough * (1 - w) + w * .88; metal *= 1 - w; alpha *= 1 - w
    o = part["sole"]; dust = clip01(.35 + .7 * n2 + .6 * n3); v = np.where(o, .26 * (1 + .12 * n3) * (1 + .5 * rid) * (1 + .55 * dust * clip01(1.1 - M("lug"))), v); v = np.where(o, v * (1 - .25 * M("lug")), v); rough = np.where(o, .86 + .05 * n3, rough); alpha = np.where(o, 0, alpha)
    st = M("stitch") * .7 * (1 - (part["face"] | part["eye"])); v = v * (1 - st) + (.88 * (1 + .1 * fine)) * st; dirt = np.where(b | o, clip01((.085 - z) / .075) * clip01(.3 + .8 * n2 + .5 * n3), 0) * .5; tone = tone * (1 - dirt[..., None]) + np.array((.92, .80, .64), np.float32) * dirt[..., None]; v = v * (1 + .55 * dirt * (v < .5)); rough = np.where(dirt > 0, rough + .15 * dirt, rough); col = v[..., None] * tone
    # skin and eyes
    f = part["face"]; sk = c["skin"]; col = np.where(f[..., None], sk, col); ls = sk @ np.array((.3, .59, .11), np.float32); rough = np.where(f, .50 + .06 * n3 - .05 * clip01(ls - .25) - .03 * fine, rough); alpha = np.where(f, 0, alpha); ec, er, em = eye_paint(c); col = np.where(em[..., None], ec, col); rough = np.where(em, er, rough); alpha = np.where(em, 0, alpha); ao = np.where(f, np.maximum(c["ao"], .25), c["ao"]); return col.clip(0, 1), alpha, rough.clip(.04, 1), metal, ao


# ================================================================ repeating detail normals
def tile_n(h, m):
    """Normal map of a repeating height map (metres), m = metres per texel."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * m); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * m); n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return Image.fromarray(np.round(n * 127.5 + 127.5).astype(np.uint8))


def wrap_noise(n, scale, seed):
    r = np.random.RandomState(seed).randn(n, n); f = np.fft.fft2(r); k = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]); a = np.fft.ifft2(f * np.exp(-(k * scale) ** 2 * 4)).real; return (a / a.std()).astype(np.float32)


def tiles(n=512):
    os.makedirs(TEX, exist_ok=True); y, x = np.mgrid[0:n, 0:n] / n; tau = 2 * np.pi
    # ripstop: 48 mm square, 64 threads each way (0.75 mm), a thicker pair every 6 mm
    T = 64; m = .048 / n; jx, jy = .10 * wrap_noise(n, 40, 1), .10 * wrap_noise(n, 40, 2); u, v = x * T + jx, y * T + jy; over = (np.floor(u) + np.floor(v)) % 2; warp_, weft = np.abs(np.sin(np.pi * u)) ** .7, np.abs(np.sin(np.pi * v)) ** .7; h = np.where(over > .5, warp_ * (.65 + .35 * np.sin(np.pi * (v % 1))), weft * (.65 + .35 * np.sin(np.pi * (u % 1)))) * .000050; rib = lambda c: np.exp(-(((c * 8) % 1 - .5) / .10) ** 2); h += .000030 * np.maximum(rib(x), rib(y)) * (.75 + .25 * np.maximum(warp_, weft)); h += .000018 * wrap_noise(n, 5, 3) + .000030 * wrap_noise(n, 60, 4); tile_n(h, m).save(f"{TEX}/chr_ripstop_n.png")
    # jersey knit: 32 mm square, 32 x 32 stitches, each a small V. All counts are powers of two, so that the small mip levels average whole stitches and threads to nothing (20 x 26 gave combed stripes in the distance)
    cx, cy, m = 32, 32, .032 / n; u, v = x * cx + .05 * wrap_noise(n, 30, 5), y * cy + .05 * wrap_noise(n, 30, 6); fu = u % 1; leg = np.abs(fu - .5) * 2; ph = (v + .75 * (1 - leg)) % 1; h = (.00012 * np.exp(-((leg - .5) / .40) ** 2) * (.45 + .55 * np.sin(np.pi * ph) ** .8)); h += .000022 * wrap_noise(n, 3, 7); tile_n(h, m).save(f"{TEX}/chr_knit_n.png")
    # leather: 40 mm square, cells of about 1.1 mm with fine valleys
    m = .040 / n; r = np.random.RandomState(8); K = 1300; pts = r.rand(K, 2) * n; from scipy.spatial import cKDTree; P9 = np.concatenate([pts + (i * n, j * n) for i in (-1, 0, 1) for j in (-1, 0, 1)]); q = np.stack([y * n, x * n], -1).reshape(-1, 2) + np.stack([wrap_noise(n, 12, 9), wrap_noise(n, 12, 10)], -1).reshape(-1, 2) * 2.2; d, _ = cKDTree(P9).query(q, k=2); e = (d[:, 1] - d[:, 0]).reshape(n, n); h = .00011 * smooth(np.clip(e / 6.5, 0, 1)) + .000025 * wrap_noise(n, 4, 11) + .000035 * wrap_noise(n, 50, 12); tile_n(h, m).save(f"{TEX}/chr_leather_n.png"); print("tiles written")
