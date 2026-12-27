"""Paint shared by the vehicles, on top of art/creatures/machine_paint.py: panel lines, rivets, sheet steel, rust, hot metal, soot, sprayed marks, price tags.
Everything is worked out per texel in model space, so it runs across chart borders. Run with the helper python (docs/ASSETS.md) behind tools/room.sh 2."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.join(HERE, "..", "creatures") not in sys.path: sys.path.insert(0, os.path.join(HERE, "..", "creatures"))
from machine_paint import *
from PIL import Image, ImageDraw, ImageFont
A = np.array


def font(size, bold=True, narrow=True):
    for p in (["/usr/share/fonts/liberation/LiberationSansNarrow-Bold.ttf"] if narrow else []) + ["/usr/share/fonts/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"]:
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return ImageFont.load_default()


class VPaint(Paint):
    # ---- drawn in the surface
    def line(s, f, where, w=.0085, dep=.0016, dark=.62):
        """Panel line where the field f is zero."""
        k = (1 - smooth(w * .45, w * .75, np.abs(f))) * where; s.h -= dep * k; s.alb *= (1 - dark * k)[:, None]; s.rough = np.maximum(s.rough, .74 * k); s.ao = s.ao * (1 - .5 * k); return k
    def rivets(s, f, along, where, off=0.0, pitch=.060, r=.0062, up=.0009):
        """A row of round heads along the line f = off (both sides of it when off > 0)."""
        a = (along / pitch) % 1 - .5; rr = np.hypot(a * pitch, np.abs(f) - off); k = (1 - smooth(r * .7, r * 1.1, rr)) * where; edge = np.exp(-((rr - r) / (r * .4))**2) * where; s.h += up * np.sqrt(np.clip(1 - (rr / (r * 1.1))**2, 0, 1)) * where - .0004 * edge; s.alb = mix(s.alb, s.alb * 1.25 + .004, k * .7); s.alb *= (1 - .34 * edge)[:, None]; s.metal = np.maximum(s.metal, .25 * k); return k
    def outline(s, pts, U, V, where, w=.0085, rows=True, pitch=.06, off=.030, r=.0062, **k):
        """Closed outline in the plane of the coordinates U, V, with a row of rivets inside when rows is set. Returns the signed distance (inside > 0)."""
        q = A(pts, float); best = np.full(len(U), 9.0); al = np.zeros(len(U)); ins = np.zeros(len(U), bool)
        for a, b in zip(q, np.roll(q, -1, 0)):
            e = b - a; L = np.linalg.norm(e); e = e / L; t = np.clip((U - a[0]) * e[0] + (V - a[1]) * e[1], 0, L); dd = np.hypot(U - a[0] - e[0] * t, V - a[1] - e[1] * t); m = dd < best; best[m] = dd[m]; al[m] = t[m]
            c = ((a[1] > V) != (b[1] > V)) & (U < (b[0] - a[0]) * (V - a[1]) / (b[1] - a[1] + 1e-12) + a[0]); ins ^= c
        s.line(best, where, w, **k)
        if rows: s.rivets(best - off, al, where * ins, 0, pitch, r)
        return np.where(ins, best, -best)
    def louver(s, u, v, lo, hi, where, pitch=.034, dep=.004):
        k = where * (u > lo[0]) * (u < hi[0]) * (v > lo[1]) * (v < hi[1]); t = (u / pitch) % 1; q = smooth(.35, .55, t) * (1 - smooth(.90, 1.0, t)) * k; s.h -= dep * q; s.alb *= (1 - .85 * q)[:, None]; s.ao = s.ao * (1 - .7 * q)

    # ---- materials
    def sheet(s, zone, seed=0, tone=.42):
        """Bare hot rolled sheet steel: bluish mill skin, bright where it was ground, brown along the edges, clouds of oil."""
        m = s.on(zone)
        if not m.any(): return m
        P = s.P[m]; a = noise(P, 3.1, 4, s.seed + 61 + seed); b = noise(P, 19, 4, s.seed + 62 + seed); g = noise(P, (6, 6, 240), 2, s.seed + 63 + seed); mill = smooth(.38, .62, .7 * a + .3 * b); col = mix(np.tile(A([.40, .395, .385]) * tone / .42, (m.sum(), 1)), np.tile(A([.155, .165, .185]) * tone / .42, (m.sum(), 1)), mill); s.alb[m] = col * (.86 + .28 * b)[:, None]; s.metal[m] = .96; s.rough[m] = np.clip(.34 + .24 * mill + .16 * (b - .5) + .06 * (g - .5), .2, .8); s.h[m] += .00005 * g
        ed = np.clip(1 - s.ed[m] / .022, 0, 1); br = smooth(.35, .75, ed * .8 + .5 * (b - .3)); s.alb[m] = mix(s.alb[m], A([.115, .068, .040]) * (.7 + .6 * b)[:, None], br * .75); s.metal[m] *= 1 - .7 * br; s.rough[m] = mix(s.rough[m], np.full(m.sum(), .78), br * .8); return m
    def rusty(s, zone, seed=0, deep=1.0):
        """A plate that stood outside for years: dark scale, orange bloom, pits, runs."""
        m = s.on(zone) if isinstance(zone, str) else zone
        if not m.any(): return m
        P = s.P[m]; a = noise(P, 2.4, 5, s.seed + 71 + seed); b = noise(P, 11, 5, s.seed + 72 + seed); c = noise(P, 75, 4, s.seed + 73 + seed); f = noise(P, 420, 2, s.seed + 74 + seed); run = noise(P, (26, 26, 1.7), 4, s.seed + 75 + seed); k = .45 * a + .35 * b + .20 * c
        dark, mid, hot, pale = A([.045, .024, .016]), A([.135, .050, .020]), A([.270, .098, .028]), A([.36, .175, .075]); col = mix(np.tile(dark, (m.sum(), 1)), np.tile(mid, (m.sum(), 1)), smooth(.34, .50, k)); col = mix(col, np.tile(hot, (m.sum(), 1)), smooth(.50, .66, k + .25 * (c - .5))); col = mix(col, np.tile(pale, (m.sum(), 1)), smooth(.60, .80, c * .6 + k * .4) * .55); col = mix(col, col * .45, smooth(.52, .70, run) * .7)
        s.alb[m] = col * (.72 + .56 * f)[:, None] * deep; s.metal[m] = .12 * (1 - smooth(.4, .6, k)); s.rough[m] = np.clip(.80 + .14 * (c - .5) - .10 * smooth(.55, .72, run), .4, .98); s.h[m] += .0007 * (c - .5) + .0005 * (b - .5) + .00025 * (f - .5); return m
    def heat(s, mask, t, seed=0):
        """Steel that has been hot: straw, purple, blue, gray along t from 0 to 1."""
        i = np.nonzero(mask)[0]; n = noise(s.P[i], 14, 4, s.seed + 81 + seed); x = np.clip(t[i] + .22 * (n - .5), 0, 1); stops = A([0, .25, .45, .62, .80, 1.0]); cols = A([[.36, .34, .31], [.34, .26, .15], [.20, .11, .13], [.095, .115, .20], [.17, .165, .16], [.075, .066, .060]]); s.alb[i] = np.stack([np.interp(x, stops, cols[:, c]) for c in range(3)], 1) * (.8 + .4 * n)[:, None]; s.metal[i] = .9; s.rough[i] = .36 + .22 * n + .2 * smooth(.8, 1, x)
    def soot(s, k, col=(.0045, .004, .004)): k = np.clip(k, 0, .96); s.alb = mix(s.alb, A(col), k); s.rough = s.rough * (1 - k) + .93 * k; s.metal *= 1 - k * .9
    def spray(s, img, c, U, V, w, h, col, depth=.06, cosm=.4, runs=0.0, seed=0, rough=.62, cover=1.0):
        """Sprayed paint from an alpha picture: soft overspray around it, thinner where the hand moved fast, runs below."""
        U, V, c = A(U, float), A(V, float), A(c, float); a = img if img.ndim == 2 else img[..., 0]; pad = int(a.shape[0] * .12); a = np.pad(a, pad); kx, ky = a.shape[1] / img.shape[1], a.shape[0] / img.shape[0]
        from scipy.ndimage import gaussian_filter
        core = s.project(a, c, U, V, w * kx, h * ky, depth, cosm)[:, 0]; mist = s.project(gaussian_filter(a, a.shape[0] * .035), c, U, V, w * kx, h * ky, depth, cosm)[:, 0]; n = noise(s.P, 9, 4, s.seed + 91 + seed); f = noise(s.P, 520, 2, s.seed + 92 + seed); k = core * np.clip(.62 + .75 * n, 0, 1) + (mist * .55 * (f > .52 - .20 * mist)) * (1 - core)
        if runs:
            q = s.P - c; u, v = q @ U, q @ V; near = (np.abs(u) < w * .5) & (np.abs(q @ np.cross(U, V)) < depth) & (s.N @ np.cross(U, V) > cosm); r = np.random.default_rng(seed + 5)
            for _ in range(int(runs)): x0 = r.uniform(-.42, .42) * w; y0 = r.uniform(-.30, .12) * h; ln = r.uniform(.10, .30) * h; wd = r.uniform(.0035, .0065); src = s.project(a, c + U * x0 + V * y0 - U * x0 - V * y0, U, V, w * kx, h * ky, depth, cosm)[:, 0]; t = (y0 - v) / ln; on = near & (np.abs(u - x0 - .004 * np.sin(v * 40)) < wd * (1 + .5 * (np.abs(t - 1) < .06))) & (t > 0) & (t < 1.03); k = np.maximum(k, on * .85)
        k = np.clip(k * cover, 0, 1); s.alb = mix(s.alb, A(col) * (.92 + .16 * f)[:, None], k); s.rough = s.rough * (1 - k) + rough * k; s.metal *= 1 - k; s.h += .00006 * k; return k
    def label(s, rgb, c, U, V, w, h, depth=.03, cosm=.4, rough=.45, worn=.35, seed=0):
        """A printed sticker or card (H, W, 3 or 4, 0..1 sRGB), scuffed."""
        im = np.dstack([np.where(rgb[..., :3] <= .04045, rgb[..., :3] / 12.92, ((rgb[..., :3] + .055) / 1.055)**2.4), rgb[..., 3] if rgb.shape[2] == 4 else np.ones(rgb.shape[:2])]); q = s.project(im, c, U, V, w, h, depth, cosm); n = noise(s.P, 60, 4, s.seed + 95 + seed); k = np.clip(q[:, 3], 0, 1) * (1 - worn * smooth(.55, .75, n)); s.alb = mix(s.alb, q[:, :3] / np.maximum(q[:, 3:], 1e-3), k); s.rough = s.rough * (1 - k) + rough * k; s.metal *= 1 - k; s.h += .00008 * k; return k


def card(lines, w=512, h=256, back="#F2C21A", ink="#141414", bar=None, border=6, sizes=None, radius=22, hole=False):
    """A price tag or sticker as picture (0..1). lines: texts from top to bottom, sizes in parts of the height."""
    S = 2; im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius * S, fill=back)
    if border: d.rounded_rectangle([border * S * 1.5, border * S * 1.5, (w - border * 1.5) * S, (h - border * 1.5) * S], radius * S * .7, outline=ink, width=border * S // 2)
    if bar: d.rectangle([0, 0, w * S, h * S * bar[0]], fill=bar[1])
    y = (bar[0] * h * S if bar else 0) + h * S * .08; sizes = sizes or [.8 / len(lines)] * len(lines)
    for t, z in zip(lines, sizes):
        z_ = int(h * S * z); f = font(z_)
        while d.textlength(t, font=f) > w * S * .90 and z_ > 8: z_ = int(z_ * .94); f = font(z_)
        b = d.textbbox((0, 0), t, font=f); d.text(((w * S - (b[2] - b[0])) / 2 - b[0], y - b[1] + (h * S * z - (b[3] - b[1])) * .35), t, font=f, fill=ink); y += h * S * z * 1.06
    if hole: r = h * S * .05; d.ellipse([w * S * .5 - r, h * S * .04, w * S * .5 + r, h * S * .04 + 2 * r], fill=(0, 0, 0, 0))
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def smaller(name, keys="e", by=2):
    """Halves a finished picture: light needs no fine grain, and the card's memory is short."""
    for k in keys: f = os.path.join(tk.TEX, f"{name}_{k}.png"); im = Image.open(f); im.resize((im.width // by, im.height // by), Image.BOX).save(f)


def look(p, zones):
    """Prints what every zone came out as; albedo in the picture's own scale."""
    for z in zones:
        m = p.on(z)
        if m.any(): print(f"  {z:9s} {m.sum():8d} texels, albedo {tk.srgb(p.alb[m].mean(0)).round(2)}, rough {p.rough[m].mean():.2f}, metal {p.metal[m].mean():.2f}")
