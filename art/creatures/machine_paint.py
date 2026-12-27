"""Layered paint for the machines, on top of texkit: base materials per zone, stripes, stencils, grooves, screws, chipped edges, scratches, dust, rain streaks, lamps.
Everything is computed per texel in model space, so patterns run across chart borders without seams."""
import os
import numpy as np
import texkit as tk
from texkit import smooth, mix, lin, noise, cells
from numba import njit, prange


@njit(parallel=True, fastmath=True)
def _lines(P, A, B, W, S):
    """Coverage 0..1 of thin capsules (scratches), tapered at the ends."""
    n = len(P); out = np.zeros(n, np.float32)
    for i in prange(n):
        for j in range(len(A)):
            bx, by, bz = B[j, 0] - A[j, 0], B[j, 1] - A[j, 1], B[j, 2] - A[j, 2]; ax, ay, az = P[i, 0] - A[j, 0], P[i, 1] - A[j, 1], P[i, 2] - A[j, 2]; l = bx * bx + by * by + bz * bz; t = (ax * bx + ay * by + az * bz) / l
            if t < 0 or t > 1: continue
            x, y, z = ax - bx * t, ay - by * t, az - bz * t; d2 = x * x + y * y + z * z; w = W[j] * (1 - (2 * t - 1)**4)
            if d2 < 4 * w * w: c = S[j] * max(0.0, 1 - np.sqrt(d2) / (w * 1.6 + 1e-9)); out[i] = max(out[i], c)
    return out


class Paint:
    def __init__(s, npz, res, ao_rays=40, ao_radius=.16, seed=3):
        d = dict(np.load(npz)); s.d = d; s.zones = [str(z) for z in d["zones"]]; cx = d["v"][d["t"]].mean(1)[:, 0]; only = ~((d["mir"] == 1) & (cx < 0)); s.mp = tk.maps(d, res, only); m = s.mp; s.P, s.N, s.z = m["P"], m["N"], m["zone"]; s.seed = seed; n = len(s.P)
        bv = tk.Bvh(d["v"], d["t"]); s.ao = bv.ao(s.P, s.N, ao_rays, ao_radius); s.ao_wide = bv.ao(s.P, s.N, max(16, ao_rays // 2), ao_radius * 3)
        ang = tk.sharp_edges(d, 22); s.ed = tk.seg_distance(s.P, ang[0][ang[2]], ang[1][ang[2]], np.maximum(ang[3][ang[2]], .45), .024); cv = ~ang[2]; s.cd = tk.seg_distance(s.P, ang[0][cv], ang[1][cv], None, .012)
        s.alb = np.zeros((n, 3)); s.rough = np.full(n, .6); s.metal = np.zeros(n); s.h = np.zeros(n); s.emit = np.zeros((n, 3)); s.mask_cover = np.ones(n); print("[paint]", npz.split("/")[-1], n, "texels, median", int(np.median(m["px"])), "px per meter", flush=True)

    def on(s, *zones): return np.isin(s.z, [s.zones.index(z) for z in zones if z in s.zones])
    def noise(s, f, o=4, seed=0, **k): return noise(s.P, f, o, s.seed * 131 + seed, **k)

    def base(s, zone, col, rough, metal=0.0, vary=.08, grain=0.0, f=9.0):
        """Fill with slow color drift, fine speckle and roughness clouds. grain = height of the powder-coat bumps in meters."""
        m = s.on(zone)
        if not m.any(): return m
        P = s.P[m]; a = noise(P, f, 4, s.seed + 11); b = noise(P, 420, 2, s.seed + 12); s.alb[m] = np.asarray(col) * (1 + vary * 2 * (a - .5) + vary * .8 * (b - .5))[:, None]; s.rough[m] = rough + .16 * (noise(P, 26, 4, s.seed + 13) - .5) + .05 * (b - .5); s.metal[m] = metal
        if grain: s.h[m] += grain * noise(P, 700, 2, s.seed + 14)
        return m

    def tint(s, mask, col, rough=None, metal=None, w=1.0, h=0.0):
        k = np.asarray(mask, float) * w; s.alb = mix(s.alb, np.asarray(col), k)
        if rough is not None: s.rough = s.rough * (1 - k) + rough * k
        if metal is not None: s.metal = s.metal * (1 - k) + metal * k
        s.h += h * k

    # ---- shapes in model space
    def box(s, lo, hi, soft=.0004):
        """1 inside an axis-aligned box."""
        d = np.minimum(s.P - np.asarray(lo), np.asarray(hi) - s.P).min(1); return smooth(-soft, soft, d)
    def facing(s, n, c=.5): n = np.asarray(n, float); return s.N @ (n / np.linalg.norm(n)) > c
    def segments(s, A, B, r): return tk.seg_distance(s.P, np.asarray(A, float), np.asarray(B, float), None, r)
    def groove(s, A, B, width=.0011, depth=.0006, where=None, dark=.55):
        """Panel lines along 3D segments."""
        d = s.segments(A, B, width * 4); k = 1 - smooth(width * .5, width * .95, d); k = k * where if where is not None else k; s.h -= depth * k; s.alb *= (1 - dark * k)[:, None]; s.rough = np.maximum(s.rough, .7 * k); s.ao = s.ao * (1 - .45 * k); return k
    def screw(s, at, nrm, r=.0036, slot=True, col=(.10, .10, .105), rough=.42):
        """Flush hex socket screw, painted and embossed."""
        at, nrm = np.asarray(at, float), np.asarray(nrm, float); nrm = nrm / np.linalg.norm(nrm); q = s.P - at; k = np.nonzero((np.abs(q) < r * 1.6).all(1) & (s.N @ nrm > .5))[0]
        if not len(k): return
        q = q[k]; q = q - np.outer(q @ nrm, nrm); d = np.linalg.norm(q, axis=1); hd = 1 - smooth(r * .92, r, d); rim = np.exp(-((d - r) / (r * .16))**2); u = np.cross(nrm, (0, .3, 1.0)); u = np.cross(nrm, (1.0, 0, 0)) if np.linalg.norm(u) < .05 else u; u /= np.linalg.norm(u); w = np.cross(nrm, u); a = np.arctan2(q @ w, q @ u); hx = d * np.cos((a + np.pi / 6) % (np.pi / 3) - np.pi / 6); sock = (1 - smooth(r * .40, r * .48, hx)) if slot else 0
        s.h[k] += -.0005 * rim - .0009 * sock + .0002 * hd; s.alb[k] = mix(s.alb[k], np.asarray(col), hd); s.metal[k] = np.maximum(s.metal[k], hd * .9); s.rough[k] = s.rough[k] * (1 - hd) + rough * hd; dk = np.clip(rim * .7 + sock * .85, 0, 1); s.alb[k] *= (1 - dk)[:, None]; s.ao[k] *= 1 - .5 * dk
    def project(s, img, c, U, V, w, h, depth=.03, cosm=.35):
        """Samples an image (H, W, 4 or alpha only, 0..1) laid on the model: center c, U = image right, V = image up, w x h meters."""
        U, V, c = (np.asarray(x, float) for x in (U, V, c)); n = np.cross(U, V); q = s.P - c; u, v = q @ U / w + .5, .5 - q @ V / h; k = np.nonzero((u > 0) & (u < 1) & (v > 0) & (v < 1) & (np.abs(q @ n) < depth) & (s.N @ n > cosm))[0]; H, W = img.shape[:2]; x, y = u[k] * W - .5, v[k] * H - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]; im = img.reshape(H, W, -1); g = lambda a, b: im[np.clip(b, 0, H - 1), np.clip(a, 0, W - 1)]
        out = np.zeros((len(s.P), im.shape[2])); out[k] = (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy; return out

    # ---- wear
    def chips(s, zones, amount=.40, width=.0050, metal_col=(.46, .45, .43), primer=(.15, .13, .11), f=95, extra=0.0):
        """Paint worn off along convex edges, but only where things rub: large calm areas keep their paint. Bare metal in the middle, a rim of primer, a small step in height."""
        m = s.on(*zones); P = s.P[m]; n = .55 * noise(P, f, 4, s.seed + 21) + .45 * noise(P, f * 3.3, 3, s.seed + 22); loc = np.clip(smooth(.44, .74, .65 * noise(P, 8, 3, s.seed + 23) + .35 * noise(P, 31, 2, s.seed + 24)) + (extra[m] if np.ndim(extra) else extra), 0, 1.3); wd = width * (.55 + .75 * loc); e = np.clip(1 - s.ed[m] / wd, 0, 1); near = s.ed[m] < wd * 2.0; k = e * (.28 + .78 * loc) + (n - .5) * .95 - (1 - amount); bare = smooth(.0, .07, k) * near; prim = smooth(-.10, -.01, k) * near
        s.alb[m] = mix(mix(s.alb[m], np.asarray(primer), prim * .6), np.asarray(metal_col) * (.75 + .5 * n)[:, None], bare * .92); s.metal[m] = np.maximum(s.metal[m] * (1 - prim * .5), bare); s.rough[m] = s.rough[m] * (1 - bare) + (.34 + .25 * n) * bare; s.h[m] -= .00018 * bare + .00008 * prim
        rub = np.clip(1 - s.ed[m] / (width * 1.4), 0, 1) ** 2 * (.15 + .5 * loc); s.alb[m] = mix(s.alb[m], s.alb[m] * 1.3 + .006, rub * (1 - bare)); s.rough[m] -= .10 * rub * (1 - bare); full = np.zeros(len(s.P)); full[m] = bare; return full
    def scratches(s, zones, count=260, length=(.015, .09), width=.00055, seed=0, light=(.30, .29, .28), metal=.5, rng_dir=None):
        m = np.nonzero(s.on(*zones))[0]
        if not len(m): return
        r = np.random.default_rng(s.seed * 7 + seed); c = m[r.integers(0, len(m), count)]; t = r.normal(size=(count, 3)) if rng_dir is None else np.asarray(rng_dir) + r.normal(size=(count, 3)) * .35; t -= s.N[c] * (t * s.N[c]).sum(1, keepdims=True); t /= np.linalg.norm(t, axis=1, keepdims=True); L = r.uniform(*length, count)[:, None] * (r.random((count, 1)) ** 1.2); A, B = s.P[c] - t * L / 2, s.P[c] + t * L / 2; k = _lines(np.ascontiguousarray(s.P[m]), A, B + 1e-6, width * r.uniform(.6, 1.7, count), r.uniform(.35, 1, count))
        s.alb[m] = mix(s.alb[m], np.asarray(light), k * .8); s.metal[m] = np.maximum(s.metal[m], k * metal); s.rough[m] = s.rough[m] * (1 - k * .5) + .4 * k * .5; s.h[m] -= .00012 * k
    def dust(s, amount=.5, col=(.165, .135, .105), low=None, up=.5):
        """Settles in corners and on top, splashes the lower parts (low = height in meters where splashing starts)."""
        n = noise(s.P, 16, 5, s.seed + 31); fine = noise(s.P, 230, 3, s.seed + 32); cav = np.clip(1 - s.ao, 0, 1) * .9 + (1 - smooth(0, .005, s.cd)) * .45; top = np.clip(s.N[:, 2], 0, 1) * up; k = cav * (.45 + .9 * n) + top * smooth(.42, .72, n) * .55
        if low: g = np.clip(1 - s.P[:, 2] / low, 0, 1); k = k + g * (smooth(.38, .70, .5 * n + .5 * fine) * .85 + .18)
        k = np.clip(k * amount * (.7 + .6 * fine), 0, .92); s.alb = mix(s.alb, np.asarray(col), k * .8); s.rough = s.rough * (1 - k) + .86 * k; s.metal *= 1 - k * .85; s.h += .00006 * k * fine; return k
    def streaks(s, zones, amount=.35, col=(.05, .042, .035), f=70):
        """Rain and oil runs on steep faces."""
        m = s.on(*zones); P = s.P[m]; steep = 1 - np.abs(s.N[m, 2]); n = noise(P, (f, f, 3.2), 3, s.seed + 41); g = noise(P, 12, 3, s.seed + 42); k = smooth(.60, .82, n) * smooth(.35, .7, g) * steep * amount; s.alb[m] = mix(s.alb[m], np.asarray(col), k); s.rough[m] = s.rough[m] * (1 - k * .5) + .32 * k * .5
    def cavity(s, k=.55): s.alb *= (1 - k * np.clip(1 - s.ao, 0, 1) ** 1.2)[:, None]
    def rust(s, zones, amount=.3, col=(.21, .075, .028)):
        m = s.on(*zones); P = s.P[m]; n = noise(P, 60, 5, s.seed + 51); g = noise(P, 9, 3, s.seed + 52); k = smooth(.60, .78, n * .7 + g * .3 + .25 * np.clip(1 - s.ao[m], 0, 1)) * amount; s.alb[m] = mix(s.alb[m], np.asarray(col) * (.6 + .8 * noise(P, 300, 2, 5))[:, None], k); s.metal[m] *= 1 - k; s.rough[m] = s.rough[m] * (1 - k) + .85 * k
    def weave(s, zone, along=900, depth=.0005):
        """Braided sleeve: crossing diagonal strands in texture space (charts of hoses run along the hose)."""
        m = s.on(zone)
        if not m.any(): return
        P = s.P[m]; T, B = s.mp["T"][m], s.mp["B"][m]; u, v = (P * T).sum(1), (P * B).sum(1); a = np.sin((u + v) * along * .7) * np.sin((u - v) * along * .7); s.h[m] += depth * .5 * a; s.alb[m] *= (.78 + .34 * (a * .5 + .5))[:, None]
    def finish(s, name, emit=False, strength=1.0, folder=tk.TEX):
        m = s.mp; n = tk.normal_map(m, s.h, strength); ao = np.clip(s.ao * .75 + s.ao_wide * .25, 0, 1); tk.save(name, m, np.clip(s.alb, .004, .95), n, ao, np.clip(s.rough, .05, 1), np.clip(s.metal, 0, 1), s.emit if emit else None, folder=folder)


def text(lines, font="LiberationSansNarrow-Bold.ttf", size=120, stencil=0, pad=16, spacing=6, align="left"):
    """White lettering on transparent as an alpha image. stencil > 0 cuts vertical bridges like a spray stencil."""
    from PIL import Image, ImageDraw, ImageFont
    f = None
    for p in ("/usr/share/fonts/liberation/", "/usr/share/fonts/TTF/", "/usr/share/fonts/noto/", "/usr/share/fonts/Adwaita/", ""):
        try: f = ImageFont.truetype(p + font, size); break
        except OSError: pass
    f = f or ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", size); t = "\n".join(lines) if isinstance(lines, (list, tuple)) else lines; im = Image.new("L", (10, 10)); b = ImageDraw.Draw(im).multiline_textbbox((0, 0), t, font=f, spacing=spacing, align=align); im = Image.new("L", (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad)); ImageDraw.Draw(im).multiline_text((pad - b[0], pad - b[1]), t, fill=255, font=f, spacing=spacing, align=align); a = np.asarray(im, np.float32) / 255
    if stencil:
        for x in range(int(size * .33), a.shape[1], int(size * .52)): a[:, x:x + stencil] = 0
    return a


def percent(res=256, holes=True, seed=4):
    """The Liquidators' mark: a percent sign made of two bullet holes and a slash. Returns alpha and hole masks."""
    y, x = np.mgrid[0:res, 0:res] / (res - 1) * 2 - 1; r = np.random.default_rng(seed); out = np.zeros((res, res)); hole = np.zeros((res, res))
    a = np.radians(38); u, v = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)           # slash from lower left to upper right
    n = noise(np.stack([x.ravel() * 3, y.ravel() * 3, np.zeros(res * res)], 1), 1.0, 4, seed).reshape(res, res) - .5
    d = np.abs((x * .80 + y * .60) + n * .05) - .075; out = np.maximum(out, 1 - smooth(-.015, .015, np.maximum(d, np.abs(-x * .60 + y * .80) - .92)))
    for cx, cy in ((-.52, -.46), (.52, .46)):
        q = np.hypot(x - cx, y - cy); t = np.arctan2(y - cy, x - cx); jag = .030 * np.sin(5 * t + 1.3) + .022 * np.sin(9 * t + .4) + .015 * np.sin(14 * t + 2) + n * .06; ringo = 1 - smooth(-.02, .02, np.abs(q - .285 - jag * .6) - .115); out = np.maximum(out, ringo); hole = np.maximum(hole, 1 - smooth(-.02, .02, q - .165 - jag))
    return out * (1 - hole), hole
