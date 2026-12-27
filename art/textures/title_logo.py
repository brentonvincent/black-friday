"""The title of the game, painted by us: every letter is a few passes of one wide flat brush that runs dry, frays and spits. No font is involved.
  ~/gen3d/.venv/bin/python art/textures/title_logo.py [size factor, default 1]     -> art/out/tex/ui/logo_title.png (2048 x 1152, transparent)
LETTERS holds the strokes (x right, y down, capital height = 1). paint() turns one stroke into ink coverage and streak pattern."""
import sys, math, os
import numpy as np, cv2
from scipy import ndimage as ndi
from texlib import noise, lin, srgb, step, mix, write, TEX, rank, TMP
W, H, SS = 2048, 1152, 2
# letter: (advance, [(points, brush width, how dry 0..1, overshoot at start, at end)])
S_ = .284
LETTERS = {
 "B": (.74, [([(.135, -.03), (.13, .5), (.12, 1.03)], S_, .25, 0, .02), ([(.00, .115), (.33, .10), (.50, .16), (.545, .27), (.47, .41), (.20, .475)], S_ * .92, .30, .03, 0), ([(.16, .49), (.42, .515), (.575, .62), (.585, .77), (.47, .875), (.24, .90), (-.02, .895)], S_ * .96, .45, 0, .05)]),
 "L": (.60, [([(.14, -.05), (.13, .5), (.12, .99)], S_, .25, .02, 0), ([(.00, .890), (.30, .885), (.66, .865)], S_ * .94, .95, .02, .10)]),
 "A": (.79, [([(.435, -.02), (.27, .50), (.075, 1.05)], S_ * .97, .55, .02, .04), ([(.375, -.05), (.52, .5), (.655, 1.06)], S_ * 1.02, .40, .02, .03), ([(.17, .735), (.60, .715)], S_ * .66, .30, 0, 0)]),
 "C": (.69, [([(.655, .25), (.56, .13), (.37, .095), (.20, .20), (.130, .42), (.130, .62), (.215, .82), (.40, .905), (.55, .875), (.655, .755)], S_, .70, .02, .05)]),
 "K": (.74, [([(.135, -.04), (.13, .5), (.12, 1.04)], S_, .30, .02, .02), ([(.66, -.02), (.45, .27), (.21, .575)], S_ * .94, .55, .04, 0), ([(.30, .40), (.48, .66), (.76, 1.09)], S_ * 1.0, .85, 0, .12)]),
 "F": (.64, [([(.135, -.02), (.12, .5), (.085, 1.10)], S_, .60, 0, .08), ([(-.02, .115), (.32, .105), (.70, .080)], S_ * .97, .80, .03, .08), ([(.13, .530), (.35, .520), (.575, .500)], S_ * .84, .70, 0, .05)]),
 "R": (.74, [([(.135, -.03), (.13, .5), (.12, 1.05)], S_, .35, 0, .03), ([(.00, .115), (.34, .10), (.52, .165), (.565, .30), (.49, .46), (.21, .545)], S_ * .94, .35, .03, 0), ([(.30, .50), (.49, .74), (.73, 1.08)], S_ * 1.0, .75, 0, .09)]),
 "I": (.31, [([(.140, -.06), (.135, .5), (.125, 1.06)], S_ * 1.05, .55, .04, .04)]),
 "D": (.73, [([(.135, -.03), (.13, .5), (.12, 1.02)], S_, .25, 0, .02), ([(.00, .115), (.30, .10), (.49, .20), (.575, .40), (.575, .60), (.49, .80), (.30, .895), (-.02, .905)], S_ * .96, .55, .03, .05)]),
 "S": (.66, [([(.64, .22), (.53, .115), (.33, .095), (.15, .19), (.155, .36), (.33, .47), (.52, .56), (.585, .72), (.50, .87), (.30, .915), (.12, .86), (.01, .74)], S_ * .96, .70, .02, .05)]),
 "E": (.63, [([(.135, -.03), (.13, .5), (.12, 1.02)], S_, .25, 0, .02), ([(-.01, .115), (.32, .105), (.64, .085)], S_ * .92, .75, .03, .07), ([(.13, .505), (.35, .495), (.55, .480)], S_ * .80, .65, 0, .05), ([(.00, .895), (.33, .885), (.68, .860)], S_ * .92, .90, .02, .09)]),
 "Y": (.72, [([(.075, -.06), (.20, .24), (.385, .565)], S_ * .98, .40, .04, 0), ([(.70, -.05), (.50, .35), (.33, .76), (.185, 1.18)], S_ * 1.03, .95, .04, .14)]),
}
KERN = {"DA": -.045, "AY": -.105, "LA": -.035, "CK": .035, "AC": -.02, "FR": -.02, "RI": -.005, "SA": -.03, "AL": .02}
def curve(pts, n=26):
    """Smooth line through the points (Catmull-Rom), evenly walked."""
    p = np.array(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]; o.append(.5 * ((2 * q[i]) + (-q[i - 1] + q[i + 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t ** 2 + (-q[i - 1] + 3 * q[i] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    return np.vstack(o + [p[-1:]])
BR = [(lambda q: q / q.std())(noise(1024, .35, 5, 420, 70 + i, ay=46) + .55 * noise(1024, .5, 3, 300, 75 + i, ay=11)) for i in range(3)]   # bristle marks: columns = across the brush, rows = along the stroke
FI = noise(1024, .2, 60, 480, 80)
def paint(shape, line, width, dry, o0, o1, seed):
    """line in pixels, width in pixels. Returns coverage 0..1, streak height, and how far along the stroke each pixel lies."""
    g = np.random.default_rng(seed); p = np.asarray(line, np.float32); u0, u1 = p[4] - p[0], p[-1] - p[-5]; p = np.vstack([p[0] - u0 / np.hypot(*u0) * max(o0, 2), p, p[-1] + u1 / np.hypot(*u1) * max(o1, 2)]); r = width / 2; pad = int(r * 1.5 + 60)
    x0, y0 = np.floor(p.min(0) - pad).astype(int); x1, y1 = np.ceil(p.max(0) + pad).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, shape[1]), min(y1, shape[0]); Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32); seg = np.diff(p, axis=0); ln = np.hypot(seg[:, 0], seg[:, 1]); cum = np.concatenate([[0], np.cumsum(ln)]); Ltot = cum[-1]
    best = np.full(X.shape, 1e9, np.float32); S = np.zeros_like(best); T = np.zeros_like(best)
    for i in range(len(seg)):
        if ln[i] < 1e-3: continue
        d = seg[i] / ln[i]; u = (X - p[i, 0]) * d[0] + (Y - p[i, 1]) * d[1]; v = -(X - p[i, 0]) * d[1] + (Y - p[i, 1]) * d[0]; lo = -1e9 if i == 0 else 0; hi = 1e9 if i == len(seg) - 1 else ln[i]; uc = np.clip(u, lo, hi); dd = np.sqrt((u - uc) ** 2 + v ** 2); k = dd < best; best[k] = dd[k]; S[k] = (uc + cum[i])[k]; T[k] = np.copysign(dd, v)[k]
    t = T / r; cut = .34 * T * g.choice([-1, 1]) * .55; s = S + cut; q = BR[seed % 3]; off = g.integers(0, 1024, 2); col = ((t * .5 + .5) * 300 + off[0]) % 1023; row = (S * 1024 / (1500 * SS / 2) + off[1]) % 1023; b = cv2.remap(q, col.astype(np.float32), row.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); f = cv2.remap(FI, ((X * .5 + off[1]) % 1023).astype(np.float32), ((Y * .5 + off[0]) % 1023).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    prog = np.clip(s / max(Ltot, 1), 0, 1); frE = (60 + 190 * dry) * SS / 2; frS = (16 + 26 * dry) * SS / 2; end = step(Ltot - frE * .55, Ltot + frE * .75, s + 26 * SS / 2 * b); sta = step(frS * .6, -frS * 1.0, s - 9 * SS / 2 * b)
    need = -2.45 + 1.55 * dry * step(.20, 1.0, prog) ** 1.3 + 3.4 * end + 7 * step(Ltot + frE * .35, Ltot + frE * .9, s) + 9 * sta + 5.5 * step(.86, 1.04, np.abs(t) + .035 * b + .010 * f) + .9 * step(.55, .98, np.abs(t)) * dry * prog; cov = step(need - .16, need + .16, b + .22 * f); cov *= np.abs(t) < 1.12; return (y0, y1, x0, x1), cov, b, prog
def spit(shape, at, direction, count, spread, reach, size, seed):
    """Drops thrown off the brush: small round ones close by, stretched ones further out."""
    g = np.random.default_rng(seed); o = np.zeros(shape, np.uint8); a0 = math.atan2(direction[1], direction[0])
    for _ in range(count):
        a = a0 + g.normal(0, spread); d = reach * g.random() ** 1.7; c = np.array(at) + d * np.array([math.cos(a), math.sin(a)]); r = size * min(.18 + g.exponential(.30), 1.1) * (1 - .55 * d / reach); L = r * g.uniform(1, 2.6); cv2.ellipse(o, (int(c[0] * 8), int(c[1] * 8)), (int(L * 8), int(max(r, .6) * 8)), math.degrees(a), 0, 360, 255, -1, cv2.LINE_AA, 3)
    return o.astype(np.float32) / 255
def main(rows, W=W, H=H, k=1.0, rise=-4.2):
    """rows = [(word, x, y, capital height, ink color, 0 = white or 1 = red ink)] in final pixels. Returns color, coverage and the function that tilts points."""
    h, w = H * SS, W * SS; col = np.zeros((h, w, 3), np.float32); alp = np.zeros((h, w), np.float32); hgt = np.zeros((h, w), np.float32); tone = np.ones((h, w), np.float32); who = np.zeros((h, w), np.float32); sd = 0
    rise = math.radians(rise); lean = .235; tr = lambda q, ox, oy, ch: np.stack([(ox + q[:, 0] * ch + (1 - q[:, 1]) * ch * lean), oy + q[:, 1] * ch], 1); piv = np.array([w / 2, h / 2]); ro = lambda q: (q - piv) @ np.array([[math.cos(rise), math.sin(rise)], [-math.sin(rise), math.cos(rise)]]) + piv
    ends = []
    for word, ox, oy, ch, idx in rows:
        x = ox * SS; ch *= SS
        for li, c in enumerate(word):
            adv, st = LETTERS[c]; g = np.random.default_rng(400 + sd); dy = g.normal(0, .010) * ch
            for pts, bw, dry, o0, o1 in st:
                sd += 1; q = curve(pts); q = q + np.stack([ndi.gaussian_filter1d(g.normal(0, .035, len(q)), 9, mode="nearest"), ndi.gaussian_filter1d(g.normal(0, .035, len(q)), 9, mode="nearest")], 1) * .35; line = ro(tr(q, x, oy * SS + dy, ch)); (y0, y1, x0, x1), cov, b, prog = paint((h, w), line, bw * ch * k, dry, o0 * ch, o1 * ch, sd)
                s_ = (slice(y0, y1), slice(x0, x1)); a = cov; keep = alp[s_]; shade = 1 + .085 * np.clip(b, -2, 2) - .10 * prog * dry; tone[s_] = tone[s_] * (1 - a) + shade * a; hgt[s_] = hgt[s_] * (1 - a) + (b * .55 + 1.2) * a; alp[s_] = np.maximum(keep, a); who[s_] = who[s_] * (1 - a) + idx * a
                if dry > .65: e = line[-1] - line[-6]; ends.append((line[-1], e / np.hypot(*e), idx, dry, sd))
            x += (adv + .030 + KERN.get(word[li:li + 2], 0)) * ch
    for at, d, idx, dry, n in ends: m = spit((h, w), at, d, int(46 * dry), .34, 330 * SS / 2 * dry, 9 * SS / 2, n); m *= step(1.0, .2, alp); alp = np.maximum(alp, m); who = who * (1 - m) + idx * m; tone = tone * (1 - m) + .95 * m
    grit = noise(w, .35, 160, 1300, 5, m=w)[:h]; blot = noise(w, 1.2, 8, 300, 6, m=w)[:h]; chip = step(2.9, 3.2, grit + .60 * blot); wornp = step(1.4, 2.6, blot + .25 * grit); alp *= 1 - np.clip(chip + .8 * wornp * step(.55, .85, grit), 0, .96)
    ink0, ink1 = np.array(WHITE, np.float32), np.array(RED, np.float32); base = mix(np.broadcast_to(ink0, (h, w, 3)), np.broadcast_to(ink1, (h, w, 3)), who); gx = ndi.sobel(ndi.gaussian_filter(hgt * alp, 1.2 * SS / 2), 1) + ndi.sobel(ndi.gaussian_filter(hgt * alp, 1.2 * SS / 2), 0); light = np.clip(1 - .075 * gx / SS * 2, .62, 1.30); grime = np.clip(1 - .13 * step(-.3, 2.2, blot) - .03 * np.clip(grit, -2, 2), .5, 1.1); c = base * (tone * light * grime)[..., None]; rd = np.clip(who, 0, 1); val = np.clip((1.02 - tone) * 3.2 + (1 - light) * 1.4 + .25 * step(0, 2, blot), 0, .85) * rd; c = mix(c, np.array([.200, .0030, .0050], np.float32), val); c = mix(c, np.array([.86, .050, .040], np.float32), np.clip((light - 1.02) * 2.2, 0, .5) * rd)
    c = mix(c, c * np.array([.80, .72, .60], np.float32), step(.6, 2.4, noise(w, 1.5, 3, 120, 8, m=w)[:h]) * .55 * (1 - who))
    return c, alp, who, ro
WHITE, RED = (.835, .815, .765), (.690, .0095, .0135)
def words(out, width):
    """The painted words alone, for banners and flyers: art/textures/photo/title_<word>.png"""
    for t, idx, w_ in (("BLACK", 0, 1560), ("FRIDAY", 1, 1760), ("SALE", 1, 1240)):
        c, a, _, _ = main([(t, 70, 90, 380, idx)], w_, 620, rise=0); ys, xs = np.where(a > .4); b = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)); c, a = c[b], a[b]; f = width / a.shape[1]; sz = (width, int(a.shape[0] * f)); c = cv2.resize(c * a[..., None], sz, interpolation=cv2.INTER_AREA); a = cv2.resize(a, sz, interpolation=cv2.INTER_AREA)
        write(os.path.join(out, f"title_{t.lower()}.png"), np.clip(np.dstack([srgb(c / np.maximum(a, 1e-3)[..., None]), a]) * 255 + .5, 0, 255).astype(np.uint8)); print("[title word]", t, sz)
def emblem_mask(size, name):
    """White mark from the drawing tools (brand.py), as a coverage picture."""
    import subprocess; t = os.path.join(TMP, f"mark_{name}.png"); code = f"import sys; sys.dont_write_bytecode = True; sys.path.insert(0, {os.path.dirname(os.path.abspath(__file__))!r}); from brand import *; p = Page({size}, {size}); " + dict(emblem=f"emblem(p, {size}/2, {size}/2, {size}*.335)", bar=f"p.barcode(0, 0, {size}, {size} * .30, 'not for resale', ink='#fff', bg=None, digits=False)")[name] + f"; render(p.svg({size}, {size}), {size}, {size}, {t!r}, 1)"; subprocess.run(["python3", "-c", code], check=True); return cv2.imread(t, -1)[..., 3].astype(np.float32) / 255
def place(mask, cx, cy, size, ang, shape):
    m = cv2.getRotationMatrix2D((mask.shape[1] / 2, mask.shape[0] / 2), ang, size / mask.shape[1]); m[:, 2] += (cx - mask.shape[1] / 2, cy - mask.shape[0] / 2); return cv2.warpAffine(mask, m, (shape[1], shape[0]), flags=cv2.INTER_AREA)
if __name__ == "__main__":
    words(os.path.join(os.path.dirname(os.path.abspath(__file__)), "photo"), 1200); c, a, who, ro = main([("BLACK", 262, 92, 356, 0), ("FRIDAY", 122, 486, 424, 1)]); h, w = a.shape; q = lambda x, y: ro(np.array([[x * SS, y * SS]], float))[0]
    scr = noise(w, .5, 10, 900, 21, ax=.10, m=w)[:h]; gr = noise(w, .1, 200, 1700, 22, m=w)[:h]; dry = step(-1.5, -.9, scr + .35 * gr)
    red, white = np.array([.690, .0095, .0135], np.float32), np.array([.80, .78, .73], np.float32); free = step(.9, .1, ndi.gaussian_filter(np.maximum.reduce([np.roll(a, (i, j), (0, 1)) for i in (-14, 0, 14) for j in (-14, 0, 14)]), 3))
    e = place(emblem_mask(1200, "emblem"), *q(1868, 246), 392 * SS, 4.2, a.shape) * dry * free; c = mix(c, red * (1 + .12 * np.clip(scr, -2, 2))[..., None], e * (1 - a)); a = np.maximum(a, e)
    bar = place(emblem_mask(1400, "bar"), *q(1005, 1010 + 118), 330 * SS, 4.2, a.shape) * step(-1.8, -1.1, scr + .5 * gr) * free; c = mix(c, white, bar * (1 - a)); a = np.maximum(a, bar)
    c = cv2.resize(c * a[..., None], (W, H), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA); c = c / np.maximum(a, 1e-3)[..., None]; c, a = np.roll(c, 30, 0), np.roll(a, 30, 0)          # centered: the lower rows are empty
    y, x = np.mgrid[0:H, 0:W]; rim = step(0, 56, np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)).astype(np.float32))                                 # the shadow ends before the picture does
    sh = rim * np.clip(ndi.gaussian_filter(np.roll(a, (7, 6), (0, 1)), 5) * .62 + ndi.gaussian_filter(a, 34) * .55, 0, .80); al = a + sh * (1 - a); s = srgb(c) * (a / np.maximum(al, 1e-3))[..., None] + np.array([.012, .012, .014]) * (1 - a / np.maximum(al, 1e-3))[..., None]
    out = np.dstack([np.clip(s * 255 + .5, 0, 255), np.clip(al * 255 + .5, 0, 255)]).astype(np.uint8); write(os.path.join(TEX, "ui", "logo_title.png"), out); print("[title]", out.shape, "ink covers", round(float((a > .5).mean()), 3), "touches edge", bool(a[0].max() > .2 or a[-1].max() > .2 or a[:, 0].max() > .2 or a[:, -1].max() > .2))
