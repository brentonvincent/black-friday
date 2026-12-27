"""Draws the store fixture textures into art/out/tex. Run with the helper environment (numpy, cv2, PIL, scipy), no GPU needed:
  ~/gen3d/.venv/bin/python art/props/retail_tex.py [palette] [trim] [labels] [peg] [zinc] [box] [banner] ...
Everything is generated here: shapes, letters and layouts are ours, fonts are the libre ones installed on this machine."""
import math, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from retail_names import *
ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex"); SCR = os.environ.get("RT_SCRATCH", os.path.join(ROOT, "build", "scratch", "props_retail"))
rng = np.random.default_rng(7)
hx = lambda s: tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))

# ---------------------------------------------------------------- helpers
def save(name, a=None, n=None, orm=None, e=None, alpha=None):
    os.makedirs(TEX, exist_ok=True)
    def put(suffix, arr):
        arr = np.clip(np.round(arr), 0, 255).astype(np.uint8); p = os.path.join(TEX, f"{name}_{suffix}.png"); tmp = p + ".tmp.png"; Image.fromarray(arr).save(tmp, compress_level=4); os.replace(tmp, p); print("saved", os.path.relpath(p, ROOT), arr.shape)
    if a is not None: put("a", a if alpha is None else np.dstack([a, alpha]))
    if n is not None: put("n", n)
    if orm is not None: put("orm", orm)
    if e is not None: put("e", e)
def normal(h, px_per_unit=1.0, wrap=True, strength=1.0):
    """Height (same unit as 1 / px_per_unit) -> OpenGL normal map, +Y up."""
    k = px_per_unit * strength
    if wrap: dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * k
    else: dy, dx = np.gradient(h * k)
    z = np.ones_like(h); l = np.sqrt(dx * dx + dy * dy + 1); return np.dstack([(-dx / l * .5 + .5) * 255, (dy / l * .5 + .5) * 255, (z / l * .5 + .5) * 255])
def tnoise(n, cells, seed, m=None):
    """Seamless smooth noise 0..1, size n (or m x n), `cells` features across (int or (y, x))."""
    m = m or n; r = np.random.default_rng(seed); cy, cx = cells if isinstance(cells, tuple) else (cells, cells); g = r.random((cy, cx)).astype(np.float32); g = np.pad(g, ((2, 3), (2, 3)), mode="wrap")
    y = (np.arange(m) + .5) / m * cy + 2 - .5 + .0; x = (np.arange(n) + .5) / n * cx + 2 - .5; mx, my = np.meshgrid(x.astype(np.float32), y.astype(np.float32)); return np.clip(cv2.remap(g, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP), 0, 1)
def fbm(n, cells, seed, oct=5, gain=.5, m=None):
    s = 0; t = 0; c = cells if isinstance(cells, tuple) else (cells, cells)
    for o in range(oct):
        q = (min(c[0] * 2 ** o, m or n), min(c[1] * 2 ** o, n)); s = s + tnoise(n, q, seed + o * 31, m) * gain ** o; t += gain ** o
    return s / t
def level(x, a, b): return np.clip((x - a) / (b - a), 0, 1)
def smooth(x, a, b): t = level(x, a, b); return t * t * (3 - 2 * t)
def blur(x, s): return cv2.GaussianBlur(x, (0, 0), s, borderType=cv2.BORDER_REFLECT)
def wblur(x, s): p = int(s * 3) + 2; return blur(np.pad(x, ((p, p), (p, p)) + ((0, 0),) * (x.ndim - 2), mode="wrap").astype(np.float32), s)[p:-p, p:-p]
def mix(a, b, t): t = t[..., None] if np.ndim(t) == 2 and np.ndim(a) == 3 or np.ndim(b) == 1 and np.ndim(t) == 2 else t; return a * (1 - t) + np.asarray(b, np.float32) * t
FONTS = {}
def font(size, style="Bold", fam="Noto Sans", stretch=None):
    key = (int(size), style, fam, stretch)
    if key not in FONTS:
        q = f"{fam}:style={(stretch + ' ' if stretch else '') + style}"; p = subprocess.run(["fc-match", "-f", "%{file}|%{index}", q], capture_output=True, text=True).stdout.split("|"); FONTS[key] = ImageFont.truetype(p[0], int(size), index=int(p[1] or 0) & 0xffff)
    return FONTS[key]
def chromium(html, w, h, out, scale=1, transparent=False):
    os.makedirs(SCR, exist_ok=True); src = os.path.join(SCR, "page.html"); open(src, "w").write(html); png = os.path.join(SCR, out)
    subprocess.run(["chromium", "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={SCR}/chr", f"--force-device-scale-factor={scale}", f"--window-size={w},{h}", f"--screenshot={png}"] + (["--default-background-color=00000000"] if transparent else []) + ["file://" + src], check=True, capture_output=True, timeout=120)
    return np.array(Image.open(png).convert("RGBA" if transparent else "RGB")).astype(np.float32)

class Part:
    """One picture of the trim sheet, drawn 3x larger, with height in mm."""
    SS = 3
    def __init__(s, w, h, mm, base="#2a2b2d", rough=.5, metal=0.0): s.w, s.h = w * 3, h * 3; s.k = w * 3 / mm; s.A = np.full((s.h, s.w, 3), hx(base), np.float32); s.H = np.zeros((s.h, s.w), np.float32); s.R = np.full((s.h, s.w), rough, np.float32); s.M = np.full((s.h, s.w), metal, np.float32); s.mm = mm
    def _apply(s, mask, col=None, hgt=0.0, bev=.4, rough=None, metal=None):
        m = mask.astype(np.float32) / 255
        if col is not None: s.A = mix(s.A, hx(col), m)
        if rough is not None: s.R = s.R * (1 - m) + rough * m
        if metal is not None: s.M = s.M * (1 - m) + metal * m
        if hgt: d = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 5) / s.k; s.H += hgt * smooth(d, 0, max(bev, 1e-3))
        return s
    def _mask(s, fn): im = Image.new("L", (s.w, s.h), 0); fn(ImageDraw.Draw(im)); return np.array(im)
    def rr(s, x0, y0, x1, y1, r=1.0, **kw): k = s.k; return s._apply(s._mask(lambda d: d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), r * k, fill=255)), **kw)
    def circ(s, x, y, r, **kw): k = s.k; return s._apply(s._mask(lambda d: d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=255)), **kw)
    def poly(s, pts, **kw): k = s.k; return s._apply(s._mask(lambda d: d.polygon([(x * k, y * k) for x, y in pts], fill=255)), **kw)
    def line(s, pts, w, **kw): k = s.k; return s._apply(s._mask(lambda d: d.line([(x * k, y * k) for x, y in pts], fill=255, width=max(1, int(w * k)), joint="curve")), **kw)
    def text(s, x, y, t, size, col="#e8e6df", style="Bold", anchor="mm", hgt=0.0, stretch=None, **kw): k = s.k; return s._apply(s._mask(lambda d: d.text((x * k, y * k), t, font=font(size * k, style, stretch=stretch), fill=255, anchor=anchor)), col=col, hgt=hgt, bev=.15, **kw)
    def screw(s, x, y, r=1.8): s.circ(x, y, r, col="#8b8d8f", hgt=.7, bev=.7, rough=.35, metal=1); return s.line([(x - r * .7, y - r * .25), (x + r * .7, y + r * .25)], r * .28, col="#303133", hgt=-.4, bev=.1)
    def wear(s, seed, amount=.5, scale=6):
        n = np.random.default_rng(seed); g = cv2.resize(n.random((scale * 4 * s.h // s.w + 2, scale * 4)).astype(np.float32), (s.w, s.h), interpolation=cv2.INTER_CUBIC); f = cv2.resize(n.random((s.h // 3, s.w // 3)).astype(np.float32), (s.w, s.h), interpolation=cv2.INTER_LINEAR)
        d = np.clip(g * .7 + f * .3, 0, 1); s.A *= (1 - amount * .35 * d)[..., None]; edge = np.abs(cv2.Laplacian(blur(s.H, 2), cv2.CV_32F)); edge = np.clip(edge / (edge.max() + 1e-6) * 3, 0, 1) * (f > .45); s.A = s.A + (150 - s.A) * (edge * amount * .35)[..., None]; s.R = np.clip(s.R + (d - .5) * .22 * amount, .05, 1); return s
    def out(s):
        ao = np.clip(1 + (s.H - blur(s.H, s.k * 1.2)) * .35, .35, 1); n = normal(s.H, s.k, False); q = lambda x: cv2.resize(x.astype(np.float32), (s.w // 3, s.h // 3), interpolation=cv2.INTER_AREA); return q(s.A), q(n), np.dstack([q(ao) * 255, q(s.R) * 255, q(s.M) * 255])

# ---------------------------------------------------------------- palette
def palette():
    n = PAL_PX // PAL_N; a = np.zeros((PAL_PX, PAL_PX, 3), np.float32); o = np.zeros_like(a); o[..., 0] = 255
    for i, (hexa, r, m) in enumerate(PAL.values()): y, x = i // PAL_N * n, i % PAL_N * n; a[y:y + n, x:x + n] = hx(hexa); o[y:y + n, x:x + n, 1] = r * 255; o[y:y + n, x:x + n, 2] = m * 255
    save("rt_palette", a, None, o)

# ---------------------------------------------------------------- trim sheet
def trim():
    N = TRIM_PX; A = np.full((N, N, 3), 90, np.float32); NM = np.zeros((N, N, 3), np.float32); NM[:] = (128, 128, 255); O = np.zeros((N, N, 3), np.float32); O[:] = (255, 128, 0)
    def paste(x, y, p):
        a, n, o = p.out() if isinstance(p, Part) else p; h, w = a.shape[:2]; A[y:y + h, x:x + w] = a; NM[y:y + h, x:x + w] = n; O[y:y + h, x:x + w] = o
    def strip(name, fn):
        x, w, mw, mh = STRIPS[name]; k = w / (mw * 1000); a = np.zeros((N, w, 3), np.float32); h = np.zeros((N, w), np.float32); r = np.full((N, w), .45, np.float32); m = np.zeros((N, w), np.float32); X = (np.arange(w) + .5) / w * mw * 1000; Y = (np.arange(N) + .5) / N * mh * 1000; X, Y = np.meshgrid(X, Y); a, h, r, m = fn(X, Y, a, h, r, m); ky = N / (mh * 1000)
        dx = np.gradient(h, axis=1) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * ky; l = np.sqrt(dx * dx + dy * dy + 1); n = np.dstack([(-dx / l * .5 + .5) * 255, (dy / l * .5 + .5) * 255, (1 / l * .5 + .5) * 255]); A[:, x:x + w] = a; NM[:, x:x + w] = n; O[:, x:x + w] = np.dstack([np.clip(1 + (h - wblur(h, 5)) * .25, .3, 1) * 255, r * 255, m * 255])
    grime = lambda w, s: fbm(w, (24, 2), s, 5, .6, N)
    def upright(X, Y, a, h, r, m):                           # white slotted standard: pairs of slots every 25.6 mm
        p = (Y % 25.6) - 12.8; slot = lambda cx: np.maximum(np.abs(X - cx) - 1.6, np.abs(p) - 6.5); s = np.minimum(slot(10), slot(22)); g = grime(a.shape[1], 5); hole = smooth(-s, -.2, .4); a[:] = (188, 185, 174); a *= (1 - .28 * g)[..., None]; a[:] = mix(a, (16, 16, 17), hole); chip = (fbm(a.shape[1], (90, 3), 9, 3, .6, N) > .70) * (np.abs(s) < 1.4); a[:] = mix(a, (120, 122, 124), chip * .8); r[:] = .42 + .25 * g; h[:] = -1.6 * hole + .25 * smooth(-np.abs(np.abs(s) - .5), -.5, 0); return a, h, r, m
    def rack(X, Y, a, h, r, m):                              # pallet rack column: teardrop holes every 50 mm, chipped evergreen paint
        p = (Y % 50) - 25; t = np.maximum(np.abs(p) - 10, np.abs(X - 40) - np.interp(np.clip(p, -10, 10), [-10, -2, 10], [8, 8, 3.2])); g = grime(a.shape[1], 15); hole = smooth(-t, -.3, .5); a[:] = (26, 78, 62); a *= (1 - .35 * g)[..., None]; ch = fbm(a.shape[1], (220, 14), 19, 3, .55, N) * .75 + .25 * fbm(a.shape[1], (12, 2), 21, 2, .5, N); c = smooth(ch, .635, .655); a[:] = mix(a, (86, 74, 64), c); m[:] = c * .6; a[:] = mix(a, (12, 12, 12), hole); r[:] = np.where(c > .5, .55, .45) + .2 * g; h[:] = -2.5 * hole - .15 * c - 1.2 * smooth(np.abs(X - 40), 36, 40); return a, h, r, m
    def flute(X, Y, a, h, r, m):                             # raw edge of corrugated board
        y = Y / 8.0; wave = 3 + 2.0 * np.sin(y * 2 * np.pi); d = np.abs(X - wave); liner = np.minimum(X, 6 - X); core = np.maximum(smooth(-d, -.55, -.25), smooth(-liner, -.6, -.35)); g = fbm(a.shape[1], (200, 2), 25, 4, .6, N); a[:] = mix(np.full_like(a, 0) + (52, 34, 20), (172, 132, 88), core); a *= (.82 + .3 * g)[..., None]; h[:] = core * 1.0; r[:] = .92; return a, h, r, m
    def ribs(X, Y, a, h, r, m): h[:] = 1.2 * np.abs(np.sin(Y / 6 * np.pi)); g = grime(a.shape[1], 35); a[:] = (40, 41, 43); a *= (.8 + .4 * g)[..., None]; r[:] = .55 + .2 * g; return a, h, r, m
    def louver(X, Y, a, h, r, m): p = (Y % 20) / 20; inx = smooth(np.minimum(X, 200 - X), 14, 17); s = smooth(p, .28, .34) * (1 - smooth(p, .92, .98)) * inx; g = grime(a.shape[1], 45); a[:] = (64, 66, 68); a *= (1 - .35 * g)[..., None]; dark = smooth(p, .28, .33) * (1 - smooth(p, .33, .62)) * inx; a[:] = mix(a, (9, 9, 10), dark); h[:] = 6 * s * (p - .3); r[:] = .5 + .25 * g; m[:] = 0; return a, h, r, m
    def webbing(X, Y, a, h, r, m): h[:] = .5 * np.sin(X * 2.6) * np.sin(Y * 2.1) - 1.0 * smooth(np.abs(X - 20), 17.5, 20); a[:] = (46, 44, 42); a *= (.85 + .25 * np.sin(X * 2.6) * np.sin(Y * 2.1))[..., None]; edge = np.abs(np.abs(X - 20) - 16) < .7; a[edge & ((Y % 5) < 3)] = (120, 112, 98); r[:] = .9; return a, h, r, m
    def treads(X, Y, a, h, r, m): u = (X + Y) % 28; v = (X - Y) % 28; d = np.minimum(np.maximum(np.abs(u - 14) - 2.2, np.abs(v - 7) - 8), np.maximum(np.abs(v - 21) - 2.2, np.abs(u - 14) - 8)); d = np.maximum(np.abs(((X + Y) % 28) - 14) - 2, np.abs((((X - Y) / 2) % 14) - 7) - 5); k = smooth(-d, -.6, .6); g = grime(a.shape[1], 55); a[:] = (112, 114, 116); a *= (.7 + .4 * g)[..., None]; h[:] = k * 1.4; m[:] = 1; r[:] = .42 + .25 * g - .1 * k; return a, h, r, m
    for n, f in dict(upright_w=upright, rack=rack, flute=flute, ribs=ribs, louver=louver, webbing=webbing, treads=treads).items(): strip(n, f)
    P = {}
    def part(name, mm, **kw): p = Part(PARTS[name][2], PARTS[name][3], mm, **kw); P[name] = p; return p
    # keypad: steel plate with 4 x 4 steel keys
    p = part("keypad", 110, base="#6c6f72", rough=.38, metal=1); p.rr(3, 3, 107, 107, 5, hgt=-1.2, bev=1, col="#54575a")
    for i, t in enumerate(["1", "2", "3", "CANCEL", "4", "5", "6", "CLEAR", "7", "8", "9", "ENTER", "", "0", "", ""]):
        x, y = i % 4, i // 4; w = 25 if x == 3 else 21; x0 = 9 + x * 23.5; y0 = 9 + y * 23.8; col = {"CANCEL": "#8f2a22", "CLEAR": "#b98a1e", "ENTER": "#2f7a43"}.get(t, "#a4a7a9"); p.rr(x0, y0, x0 + w, y0 + 20, 2.5, col=col, hgt=2.2, bev=1.0, rough=.3, metal=.2 if x == 3 and t else 1); p.text(x0 + w / 2, y0 + 10, t, 10 if len(t) < 2 else 4.6, "#17181a" if len(t) < 2 else "#f0ece2", hgt=-.3)
    p.wear(1, .7)
    p = part("register", 150, base="#2b2d30", rough=.55)
    for i in range(36):
        x, y = i % 6, i // 6; col = ["#d9d5ca"] * 4 + ["#7aa0b8", "#c96a34"]; p.rr(6 + x * 23.4, 6 + y * 23.4, 26.5 + x * 23.4, 26.5 + y * 23.4, 2.5, col=col[x], hgt=3, bev=1.4, rough=.45)
        if x < 4: p.text(16.2 + x * 23.4, 16.2 + y * 23.4, "789+456-123×0.00=FEDCBAVOID"[(x + y * 4) % 24], 9, "#2a2b2d")
    p.wear(2, .8)
    p = part("wheel", 125, base="#232425", rough=.75); p.circ(62.5, 62.5, 61, col="#2c2c2d", hgt=4, bev=5); p.circ(62.5, 62.5, 46, col="#8e8b84", hgt=-3, bev=2, rough=.5); p.circ(62.5, 62.5, 40, col="#a5a299", hgt=1.5, bev=4)
    for i in range(6): t = i * math.pi / 3; p.circ(62.5 + 26 * math.cos(t), 62.5 + 26 * math.sin(t), 7.5, col="#3a3937", hgt=-3, bev=1.5)
    p.circ(62.5, 62.5, 14, col="#77797b", hgt=3, bev=1.5, rough=.4, metal=1); p.circ(62.5, 62.5, 8, col="#93979a", hgt=3, bev=1, rough=.3, metal=1); p.wear(3, 1.2, 9)
    p = part("scanner", 160, base="#3a3c3e", rough=.35, metal=1); p.rr(6, 6, 154, 154, 6, col="#9a9da0", hgt=1, bev=1.5, rough=.28, metal=1); p.rr(22, 22, 138, 138, 4, col="#0d1012", hgt=-1.5, bev=1, rough=.05, metal=0)
    for a, b in (((30, 80), (130, 80)), ((80, 30), (80, 130)), ((45, 45), (115, 115)), ((45, 115), (115, 45))): p.line([a, b], 1.2, col="#7a1712")
    p.wear(4, .6)
    p = part("laptop_keys", 300, base="#17181a", rough=.55)
    rows = ["`1234567890-=<", ">QWERTYUIOP[]|", "^ASDFGHJKL;'__", "^ZXCVBNM,./___", "cfoa_____aoclrd"]
    for y, row in enumerate(rows):
        x = 4.0; y0 = 4 + y * 22.6; seq = {0: [1] * 13 + [1.7], 1: [1.5] + [1] * 12 + [1.2], 2: [1.8] + [1] * 11 + [1.9], 3: [2.3] + [1] * 10 + [2.4], 4: [1.2, 1.2, 1.2, 1.2, 5.6, 1.2, 1.2, .95, .95]}[y]; u = (292 - (len(seq) - 1) * 2.2) / sum(seq)
        for i, w in enumerate(seq): p.rr(x, y0, x + w * u, y0 + 20, 2, col="#232427", hgt=1.6, bev=.7, rough=.5); c = row[i] if i < len(row) and row[i] not in "_<>^|cfoalrd" else ""; p.text(x + min(6, w * u / 2), y0 + 7, c, 7, "#c4c2ba", style="Regular"); x += w * u + 2.2
    p.wear(5, .6)
    p = part("pinpad", 82, base="#1f2123", rough=.42); p.rr(2, 2, 80, 154, 7, col="#292b2e", hgt=2.5, bev=2.5); p.rr(9, 12, 73, 58, 2, col="#0b1214", hgt=-1, bev=.6, rough=.08); p.text(41, 30, "INSERT CARD", 7.6, "#86d8c0"); p.text(41, 44, "$ 0.00", 9, "#86d8c0")
    for i in range(12): x, y = i % 3, i // 3; p.rr(11 + x * 21, 66 + y * 16, 29 + x * 21, 79 + y * 16, 2.5, col="#cfccc2", hgt=1.6, bev=.8); p.text(20 + x * 21, 72.4 + y * 16, "123456789*0#"[i], 9, "#1c1d1f")
    for i, c in enumerate(("#a3322a", "#c39a22", "#34814a")): p.rr(11 + i * 21, 131, 29 + i * 21, 142, 2.5, col=c, hgt=1.6, bev=.8)
    p.rr(22, 147, 60, 151, 1, col="#060606", hgt=-2, bev=.5); p.wear(6, .7)
    p = part("vent", 200, base="#4b4e50", rough=.5); [p.rr(12, 14 + i * 16.2, 188, 22.5 + i * 16.2, 4, col="#0b0b0c", hgt=-5, bev=2.5) for i in range(11)]; [p.screw(x, y, 3) for x in (6, 194) for y in (6, 194)]; p.wear(7, .8)
    p = part("lens", 44, base="#1a1b1c", rough=.4); p.circ(22, 22, 21, col="#232425", hgt=2, bev=2); p.circ(22, 22, 15, col="#0a0a0b", hgt=-2, bev=1.5, rough=.2); p.circ(22, 22, 10, col="#0c1016", hgt=1.5, bev=8, rough=.03); p.circ(19, 19, 3, col="#1f2c46", rough=.03); p.circ(22, 22, 4, col="#030304")
    for i in range(10): t = i * math.pi / 5; p.circ(22 + 17.8 * math.cos(t), 22 + 17.8 * math.sin(t), 1.5, col="#5a2220", hgt=.4, rough=.2)
    p = part("cashslot", 230, base="#5a5d60", rough=.38, metal=1); p.rr(8, 8, 222, 57, 5, col="#34373a", hgt=-3, bev=2); p.rr(22, 24, 208, 40, 3, col="#08090a", hgt=-6, bev=2, rough=.7, metal=0); p.line([(22, 22), (208, 22)], 2, col="#8d9194", hgt=1); p.text(115, 50, "TAKE CASH", 7, "#cfd3d0"); p.wear(8, .8)
    p = part("cardslot", 120, base="#26282b", rough=.4); p.rr(6, 6, 114, 41, 6, col="#1f7a52", hgt=3, bev=3, rough=.25); p.rr(16, 18, 104, 25, 2, col="#040505", hgt=-5, bev=1); p.text(60, 34, "INSERT CARD", 7, "#dff5e8"); p.wear(9, .6)
    p = part("receipt", 120, base="#26282b", rough=.4); p.rr(6, 6, 114, 41, 4, col="#3a3d40", hgt=2, bev=2); p.rr(18, 17, 102, 24, 2, col="#040505", hgt=-5, bev=1); p.poly([(30, 21), (84, 21), (86, 41), (28, 41)], col="#dcd8cc", hgt=.8, bev=.5, rough=.8); p.text(57, 32, "VALUE CENTER", 5, "#4a4a48"); p.wear(10, .5)
    p = part("coins", 90, base="#4d5053", rough=.36, metal=1); p.rr(4, 4, 86, 61, 4, col="#a4a7a9", hgt=1.5, bev=1.5, rough=.3, metal=1); p.rr(20, 14, 24, 44, 1.5, col="#060606", hgt=-4, bev=.8, metal=0); p.circ(60, 28, 13, col="#8b8e90", hgt=2, bev=3, metal=1); p.circ(60, 28, 8, col="#3a3c3e", hgt=-2, bev=2, metal=1); p.text(22, 53, "COINS", 6, "#1c1d1f"); p.text(60, 53, "RETURN", 6, "#1c1d1f"); p.wear(11, .8)
    p = part("gauge", 46, base="#8f9294", rough=.3, metal=1); p.circ(23, 23, 22, col="#a9abad", hgt=2, bev=2, rough=.25, metal=1); p.circ(23, 23, 18, col="#ece8dc", hgt=-1, bev=.6, rough=.12, metal=0)
    for i in range(40): t = math.radians(150 + i * 3); p.line([(23 + 13 * math.cos(t), 23 + 13 * math.sin(t)), (23 + 16.5 * math.cos(t), 23 + 16.5 * math.sin(t))], 1.4, col="#b8322a" if i < 13 else "#2f8a48" if i < 27 else "#b8322a")
    p.line([(23, 23), (23 + 11 * math.cos(math.radians(262)), 23 + 11 * math.sin(math.radians(262)))], 1.2, col="#17181a"); p.circ(23, 23, 2, col="#17181a"); p.text(23, 33, "OK", 5, "#2b2c2e")
    p = part("speaker", 100, base="#1d1e20", rough=.6); p.circ(50, 50, 47, col="#26272a", hgt=2, bev=3)
    for i in range(-6, 7):
        for j in range(-6, 7):
            x, y = 50 + i * 6.6 + (j % 2) * 3.3, 50 + j * 5.8
            if (x - 50) ** 2 + (y - 50) ** 2 < 1550: p.circ(x, y, 1.9, col="#050505", hgt=-2, bev=.7)
    p = part("lock", 30, base="#5e6063", rough=.35, metal=1); p.circ(15, 15, 14, col="#b4b6b8", hgt=2, bev=1.5, rough=.25, metal=1); p.circ(15, 15, 9, col="#a7884a", hgt=-.6, bev=.6, rough=.3, metal=1); p.rr(13.8, 9, 16.2, 21, .6, col="#0a0a0a", hgt=-3, bev=.4); p.wear(12, .6)
    p = part("screw", 16, base="#5e6063", rough=.45, metal=1); p.circ(8, 8, 7.4, col="#8d9092", hgt=2, bev=2.4, rough=.35, metal=1); p.line([(3, 8), (13, 8)], 1.5, col="#1a1a1b", hgt=-1, bev=.3); p.line([(8, 3), (8, 13)], 1.5, col="#1a1a1b", hgt=-1, bev=.3); p.wear(13, .8)
    p = part("vend_keys", 105, base="#1d1f22", rough=.4)
    names = ["RUSH HOUR", "RUSH HOUR", "RUSH LITE", "DECAF RUSH", "TAP DANCE", "2ND RATE", "ROOT CAUSE", "SOLD OUT"]; cols = ["#d8322a", "#d8322a", "#3a86c8", "#b9b3a2", "#3aa0b8", "#7a2420", "#8a5a2a", "#4a4a4a"]
    for i in range(8): y = 8 + i * 34; p.rr(6, y, 99, y + 28, 4, col=cols[i], hgt=3, bev=2, rough=.22); p.text(44, y + 14, names[i], 10.5, "#f7f2e6", style="ExtraCondensed Black"); p.circ(88, y + 14, 4.5, col="#f3eee2" if i < 7 else "#ff5a3a", hgt=1, bev=1)
    p.wear(14, .5)
    p = part("claw_deck", 400, base="#2b1f4a", rough=.35)
    for i in range(14): p.poly([(i * 34 - 40, 0), (i * 34 - 20, 0), (i * 34 - 100, 225), (i * 34 - 120, 225)], col="#3a2a66")
    p.circ(110, 112, 62, col="#111214", hgt=3, bev=4, rough=.5); p.circ(110, 112, 40, col="#1c1d20", hgt=-3, bev=6); p.text(110, 192, "MOVE", 18, "#f2b22a")
    p.circ(270, 112, 40, col="#c4c6c8", hgt=5, bev=4, rough=.25, metal=1); p.circ(270, 112, 32, col="#d3281e", hgt=6, bev=8, rough=.2); p.text(270, 112, "GRAB", 17, "#fff4e4"); p.text(270, 192, "ONE TRY, NO MERCY", 13, "#f2b22a"); p.rr(335, 60, 385, 160, 5, col="#a4a7a9", hgt=2, bev=2, rough=.3, metal=1); p.rr(357, 78, 363, 128, 2, col="#060606", hgt=-4, bev=1); p.text(360, 146, "$", 18, "#1b1c1e"); p.wear(15, .8)
    p = part("ports", 200, base="#1f2022", rough=.5); [p.rr(8 + i * 15, 8, 20 + i * 15, 15, 1, col="#050505", hgt=-3, bev=.6) for i in range(5)]; [p.rr(92 + i * 22, 6, 110 + i * 22, 24, 1, col="#08090a", hgt=-4, bev=.8) for i in range(3)]; [p.circ(170 + i * 11, 18, 3.6, col=c, hgt=-1, bev=.8) for i, c in enumerate(("#3a8a4a", "#b04a6a"))]; p.rr(8, 22, 70, 31, 2, col="#0b0b0c", hgt=-3, bev=1)
    p = part("touchpad", 100, base="#1d1e20", rough=.45); p.rr(3, 3, 97, 63, 4, col="#28292c", hgt=-.6, bev=.6, rough=.35); p.line([(50, 52), (50, 63)], .5, col="#101112")
    p = part("outlet", 70, base="#c9c5b8", rough=.4); p.rr(3, 3, 67, 107, 6, col="#d4d0c3", hgt=2.5, bev=2.5)
    for y in (33, 77): p.rr(17, y - 15, 53, y + 15, 9, col="#c4c0b3", hgt=.8, bev=.8); [p.rr(x, y - 9, x + 2.4, y + 1, .6, col="#0b0b0b", hgt=-3, bev=.5) for x in (26, 42)]; p.circ(35, y + 8, 2.4, col="#0b0b0b", hgt=-3, bev=.5)
    p.screw(35, 55, 2.6); p.wear(16, .7)
    p = part("warn_a", 85, base="#d8a51d", rough=.45); p.rr(1.5, 1.5, 83.5, 48.5, 2, col="#1a1a1a"); p.rr(3, 3, 82, 47, 1.5, col="#e2b02a"); p.poly([(16, 10), (28, 32), (4, 32)], col="#1a1a1a"); p.text(16, 25, "!", 16, "#e2b02a"); p.text(56, 13, "WARNING", 9, "#1a1a1a", style="Black"); p.text(55, 25, "Tipping or rocking may", 4.6, "#1a1a1a"); p.text(55, 31, "cause serious regret.", 4.6, "#1a1a1a"); p.text(43, 41, "Keep hands clear of moving parts", 4.4, "#1a1a1a"); p.wear(17, .8)
    p = part("warn_b", 85, base="#e4dfd2", rough=.45); p.rr(1.5, 1.5, 83.5, 48.5, 2, col="#a3271f"); p.rr(3, 13, 82, 47, 1, col="#e4dfd2"); p.text(42.5, 7.4, "NOTICE", 8, "#f3eee2", style="Black"); p.text(42.5, 22, "Authorized personnel only.", 5.4, "#222"+"222"); p.text(42.5, 30, "If you can read this, please", 4.8, "#222222"); p.text(42.5, 36.5, "tell your manager.", 4.8, "#222222"); p.wear(18, .8)
    p = part("barcode", 60, base="#e9e6dc", rough=.5); r = np.random.default_rng(4); x = 4.0
    while x < 55: w = r.choice([.5, .5, 1, 1.5]); p.rr(x, 3, x + w, 22, 0, col="#141414"); x += w + r.choice([.5, .5, 1, 1.5])
    p.text(30, 26, "0 41799 06215 3", 4.4, "#141414")
    # breaker panel inside: two columns of switches
    p = part("breakers", 420, base="#5f6467", rough=.5); p.rr(12, 12, 408, 500, 4, col="#74797b", hgt=-2, bev=1.5); p.text(210, 32, "CIRCUIT DIRECTORY", 13, "#e6e2d6")
    labs = ["LIGHTS A", "LIGHTS B", "SIGNS", "REGISTERS", "TERMINALS", "SPARE", "HVAC 1", "HVAC 2", "PA SYSTEM", "NIGHT LTS", "SPARE", "MUSIC (NO)", "OUTLETS N", "OUTLETS S", "CAMERAS", "DOORS", "ICE", "BREAK RM", "FANS", "SPARE"]
    for i in range(20):
        c, q = i % 2, i // 2; x0 = 100 if c == 0 else 212; y0 = 52 + q * 43; p.rr(x0, y0, x0 + 108, y0 + 38, 2, col="#1b1c1e", hgt=8, bev=3, rough=.45); on = i not in (5, 10, 13); xx = x0 + (62 if c == 0 else 14) + (0 if on else (-18 if c == 0 else 18)); p.rr(xx, y0 + 9, xx + 32, y0 + 29, 2, col="#2b2d2f", hgt=7, bev=3); p.text(xx + 16, y0 + 19, "ON" if on else "OFF", 8, "#e8e4d8" if on else "#e0523a"); lx = 54 if c == 0 else 366; p.rr(lx - 36, y0 + 8, lx + 36, y0 + 30, 1, col="#d8d2c0", rough=.8); p.text(lx, y0 + 19, labs[i], 9.5, "#2a2a28", style="SemiCondensed Medium")
    p.wear(19, .9)
    p = part("hinge", 24, base="#6c6f72", rough=.4, metal=1); p.rr(8, 2, 16, 64, 3, col="#8c9092", hgt=5, bev=4, metal=1); [p.line([(8, y), (16, y)], .8, col="#1a1a1a", hgt=-2) for y in (17, 33, 49)]
    p = part("plate", 100, base="#8d9092", rough=.35, metal=1); p.rr(2, 2, 98, 73, 3, col="#a7aaac", hgt=1, bev=1, metal=1); [p.screw(x, y, 3) for x in (8, 92) for y in (8, 67)]; p.wear(20, .8)
    p = part("monitor_back", 380, base="#1f2022", rough=.55); [p.rr(120, 20 + i * 9, 260, 24 + i * 9, 1.5, col="#060606", hgt=-2, bev=1) for i in range(9)]; p.rr(150, 130, 230, 210, 4, col="#26282a", hgt=3, bev=2); [p.screw(x, y, 4) for x in (160, 220) for y in (140, 200)]; p.rr(20, 230, 120, 270, 2, col="#d6d2c6"); [p.rr(24, 236 + i * 7, 90, 238 + i * 7, 0, col="#55"+"5555") for i in range(4)]
    p = part("basket", 420, base="#1c1d1f", rough=.5)
    for y in range(7):
        for x in range(19): p.rr(10 + x * 21.3, 14 + y * 37, 25 + x * 21.3, 43 + y * 37, 3, col="#070707", hgt=-4, bev=1.5)
    p = part("slots_h", 100, base="#55585b", rough=.45); [p.rr(12, 12 + i * 12, 88, 17 + i * 12, 2.5, col="#0a0a0b", hgt=-3, bev=1.2) for i in range(7)]
    p = part("knob", 50, base="#2a2b2d", rough=.45); p.circ(25, 25, 23, col="#1a1b1d", hgt=4, bev=3); p.circ(25, 25, 16, col="#303236", hgt=4, bev=3); p.line([(25, 25), (25, 10)], 2.4, col="#e8e4d8", hgt=.5)
    p = part("keys_row", 320, base="#17181a", rough=.55); [p.rr(3 + i * 22.6, 4, 23 + i * 22.6, 36, 2, col="#232427", hgt=1.4, bev=.7) for i in range(14)]
    p = part("peel", 110, base="#e6e2d6", rough=.7); p.rr(4, 4, 106, 86, 3, col="#efece1", hgt=.2); [p.rr(12, 14 + i * 11, 40 + (i * 37) % 50, 18 + i * 11, 0, col="#6a6862") for i in range(6)]; p.wear(21, 1)
    p = part("grille", 140, base="#26282a", rough=.5, metal=.6)
    for i in range(12):
        for j in range(12): p.rr(8 + i * 10.6, 8 + j * 10.6, 14.5 + i * 10.6, 14.5 + j * 10.6, 2, col="#050506", hgt=-3, bev=1)
    for n, q in P.items(): paste(PARTS[n][0], PARTS[n][1], q)
    miss = set(PARTS) - set(P)
    if miss: print("!! not drawn", miss)
    save("rt_trim", A, NM, O)

def peg():
    """Pegboard back panel, one tile = 0.1 m, holes every 25 mm."""
    n = 512; k = n / 100; y, x = np.mgrid[0:n, 0:n] / k; d = np.hypot((x % 25) - 12.5, (y % 25) - 12.5); hole = smooth(-d, -3.3, -2.9); a = np.full((n, n, 3), (178, 172, 156), np.float32) * (.92 + .12 * fbm(n, 6, 3))[..., None]; a = mix(a, (22, 20, 18), hole); h = -2.0 * hole + .25 * smooth(-np.abs(d - 3.6), -.7, 0); r = .62 + .12 * fbm(n, 12, 8); save("rt_peg", a, normal(h, k), np.dstack([(1 - .5 * hole) * 255, r * 255, 0 * r]))

# ---------------------------------------------------------------- drink labels and small packs
def store_svg(call, w, h):
    """The shared store logo (art/textures/brand.py, read only) as SVG text."""
    code = f"import sys; sys.dont_write_bytecode=True; sys.path.insert(0, {os.path.join(ROOT, 'art', 'textures')!r}); from brand import *; p = Page({w}, {h}); {call}; print(p.svg())"
    r = subprocess.run(["python3", "-c", code], capture_output=True, text=True, cwd=ROOT); assert r.returncode == 0, r.stderr[-600:]; return r.stdout.strip()

def labels():
    """Flat artwork drawn as one HTML page, 2048 x 2048."""
    F = "font-family:'Noto Sans';"; SF = "font-family:'Noto Serif';"; out = []
    def box(r, bg, inner, extra=""): x, y, w, h = r; out.append(f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;overflow:hidden;background:{bg};{extra}'>{inner}</div>")
    def t(x, y, s, size, col, fam=F, w=800, extra="", anchor="50%"): return f"<div style=\"position:absolute;left:{x}px;top:{y}px;transform:translate(-{anchor},-50%);white-space:nowrap;{fam}font-weight:{w};font-size:{size}px;color:{col};line-height:1;{extra}\">{s}</div>"
    def svg(w, h, body): return f"<svg style='position:absolute;left:0;top:0' width='{w}' height='{h}'>{body}</svg>"
    def bars(x, y, w=70, h=34, seed=1):
        r = np.random.default_rng(seed); s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='#efece2'/>"; q = x + 4
        while q < x + w - 5: b = r.choice([1, 1, 2, 3]); s += f"<rect x='{q}' y='{y + 3}' width='{b}' height='{h - 8}' fill='#111'/>"; q += b + r.choice([1, 2, 2])
        return s
    def facts(x, y, w=86, h=150, col="#111", bg="#efece2"):
        s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{bg}' stroke='{col}' stroke-width='1.5'/><text x='{x + 4}' y='{y + 13}' font-family='Noto Sans' font-weight='900' font-size='9.8' fill='{col}'>Nutrition Facts</text><rect x='{x + 4}' y='{y + 18}' width='{w - 8}' height='4' fill='{col}'/>"
        for i, l in enumerate(["Calories  140", "Total Fat 0g  0%", "Sodium 45mg  2%", "Total Carb 38g 14%", "Sugars 38g", "Regret 100%", "Vitamin C  0%", "Iron (y)  12%"]): s += f"<text x='{x + 4}' y='{y + 34 + i * 14}' font-family='Noto Sans' font-weight='{700 if i == 0 else 500}' font-size='{10 if i == 0 else 8}' fill='{col}'>{l}</text><rect x='{x + 4}' y='{y + 37 + i * 14}' width='{w - 8}' height='.8' fill='{col}'/>"
        return s
    small = "ALL SALES FINAL. BEST BEFORE THE SALE ENDS. SHAKE GENTLY, REGRET FIRMLY."
    D = {}                                                   # name: (background, main art, brand lines)
    D["second_rate"] = ("linear-gradient(180deg,#7c1416,#a81c1e 50%,#6a0f12)", "<path d='M-20 190 C120 120 240 250 540 130 L540 175 C250 290 130 165 -20 232Z' fill='#f1e7d2'/>", [(256, 92, "Second Rate", 47, "#f6efdd", SF, 900, "font-style:italic;letter-spacing:-2px"), (256, 146, "COLA", 34, "#f2b53a", F, 900, "letter-spacing:12px"), (256, 240, "BETTER THAN THIRD", 12, "#f6efdd", F, 700, "letter-spacing:3px")])
    D["lime_mgmt"] = ("linear-gradient(180deg,#8fc02e,#4f8d1c)", "".join(f"<circle cx='{x}' cy='{y}' r='{r}' fill='#d9ef8a' opacity='.55'/>" for x, y, r in ((150, 40, 16), (190, 210, 24), (330, 34, 22), (372, 200, 15), (120, 150, 9), (400, 110, 11))) + "<circle cx='256' cy='128' r='104' fill='#eef7c8'/><circle cx='256' cy='128' r='92' fill='#79ad27'/>", [(256, 104, "LIME", 60, "#ffffff", F, 900, "letter-spacing:-2px"), (256, 152, "MANAGEMENT", 24, "#153a10", F, 900, "letter-spacing:1px"), (256, 184, "sparkling soda", 15, "#eef7c8", F, 600, "")])
    D["you_late"] = ("linear-gradient(180deg,#f08a1c,#d85f10)", "<g transform='translate(256,128)'>" + "".join(f"<path d='M0 0 L-16 -170 L16 -170Z' fill='#f9b13c' opacity='.7' transform='rotate({a})'/>" for a in range(0, 360, 30)) + "</g><rect x='130' y='76' width='252' height='104' rx='52' fill='#fff3da'/>", [(256, 108, "ORANGE", 40, "#c8480a", F, 900, "letter-spacing:-1px"), (256, 148, "you late?", 30, "#2b1a10", SF, 800, "font-style:italic"), (256, 206, "ORANGE SODA", 14, "#fff3da", F, 800, "letter-spacing:4px")])
    D["punch_out"] = ("#a3132a", "<path d='M0 0H512V60L0 110Z' fill='#d62a44'/><path d='M0 256H512V200L0 170Z' fill='#5e0a18'/>", [(256, 100, "PUNCH", 66, "#ffffff", F, 900, "transform:translate(-50%,-50%) skewX(-10deg)"), (256, 154, "OUT EARLY", 28, "#ffd34a", F, 900, "letter-spacing:3px"), (256, 200, "fruit drink, 2% fruit", 14, "#ffdfe3", F, 600, "")])
    D["tap_dance"] = ("linear-gradient(180deg,#e9f3f6,#a9d3e2)", "<path d='M-10 170 Q60 130 130 170 T270 170 T410 170 T550 170 V260 H-10Z' fill='#4d9fc0'/><path d='M-10 196 Q60 160 130 196 T270 196 T410 196 T550 196 V260 H-10Z' fill='#1f6f96'/>", [(256, 74, "Tap Dance", 54, "#14506e", SF, 700, "letter-spacing:-1px"), (256, 122, "PURIFIED WATER", 17, "#14506e", F, 700, "letter-spacing:5px"), (256, 226, "sourced from a very nice sink", 13, "#e9f3f6", F, 600, "")])
    D["oils_well"] = ("#f0dc9a", "<rect x='0' y='0' width='512' height='34' fill='#3f6a2a'/><rect x='0' y='222' width='512' height='34' fill='#3f6a2a'/><ellipse cx='256' cy='128' rx='150' ry='80' fill='#fff7dc' stroke='#c98f1c' stroke-width='5'/>", [(256, 108, "Oil's Well", 48, "#8a4a10", SF, 900, ""), (256, 150, "VEGETABLE OIL", 19, "#3f6a2a", F, 800, "letter-spacing:3px"), (256, 178, "that fries well", 14, "#8a4a10", SF, 600, "font-style:italic"), (256, 239, "48 FL OZ (1.42 L)", 14, "#f0dc9a", F, 700, "")])
    D["soy_far"] = ("#16110e", "<circle cx='256' cy='122' r='82' fill='#a5231c'/><path d='M150 210 H362' stroke='#d8b060' stroke-width='3'/>", [(256, 104, "SOY FAR", 44, "#f3e6c8", F, 900, "letter-spacing:2px"), (256, 142, "SO GOOD", 24, "#d8b060", F, 800, "letter-spacing:5px"), (256, 228, "brewed soy sauce", 16, "#f3e6c8", SF, 600, "")])
    D["ketchup_later"] = ("#b5161a", "<path d='M96 40 H416 L396 216 H116Z' fill='#f7f1e2'/><path d='M96 40 H416' stroke='#2f7a34' stroke-width='14'/>", [(256, 104, "Ketchup", 52, "#b5161a", SF, 900, ""), (256, 148, "LATER", 34, "#2f7a34", F, 900, "letter-spacing:8px"), (256, 190, "tomato, sugar, denial", 14, "#4a2a20", F, 600, "")])
    D["grape_nephew"] = ("linear-gradient(180deg,#5b2a86,#35124f)", "".join(f"<circle cx='{256 + dx}' cy='{70 + dy}' r='19' fill='#8a55bd'/><circle cx='{250 + dx}' cy='{64 + dy}' r='6' fill='#c9a7e6'/>" for dx, dy in ((-40, 0), (0, 0), (40, 0), (-20, 26), (20, 26))), [(256, 142, "Grape Nephew", 39, "#f3e4ff", SF, 800, "letter-spacing:-1px"), (256, 184, "JUICE DRINK", 18, "#f2c23a", F, 800, "letter-spacing:5px"), (256, 220, "contains one (1) grape", 13, "#d9bdf0", F, 600, "")])
    D["root_cause"] = ("#4b2a16", "<rect x='110' y='30' width='292' height='196' rx='14' fill='none' stroke='#d8a452' stroke-width='6'/><rect x='122' y='42' width='268' height='172' rx='8' fill='#6a3d1f'/>", [(256, 94, "ROOT CAUSE", 40, "#f4e2bd", F, 900, ""), (256, 138, "analysis", 32, "#d8a452", SF, 700, "font-style:italic"), (256, 184, "OLD FASHIONED ROOT BEER", 14, "#f4e2bd", F, 700, "letter-spacing:1px")])
    D["ice_tea"] = ("linear-gradient(180deg,#e8b84a,#c47a1c)", "<path d='M0 200 L60 150 L120 196 L190 140 L256 200 L320 150 L390 198 L450 146 L512 200 V256 H0Z' fill='#f8f2df'/>", [(256, 82, "Nice Try", 58, "#5a2308", SF, 900, ""), (256, 132, "ICED TEA", 28, "#fff6dc", F, 900, "letter-spacing:6px"), (256, 226, "LEMON, ALLEGEDLY", 15, "#8a4a10", F, 800, "letter-spacing:3px")])
    D["sparkle"] = ("#f5f3ee", "".join(f"<circle cx='{int(x)}' cy='{int(y)}' r='{r:.1f}' fill='#e0569a' opacity='.55'/>" for x, y, r in zip(np.random.default_rng(3).random(40) * 512, np.random.default_rng(4).random(40) * 256, np.random.default_rng(5).random(40) * 9 + 2)) + "<rect x='140' y='74' width='232' height='100' fill='#f5f3ee'/>", [(256, 106, "BUBBLE", 50, "#1c1c22", F, 300, "letter-spacing:4px"), (256, 146, "TROUBLE", 26, "#e0569a", F, 900, "letter-spacing:9px"), (256, 204, "berry seltzer, no calories, no point", 13, "#1c1c22", F, 500, "")])
    for i, n in enumerate(DRINKS):
        bg, art, tx = D[n]; b = svg(512, 256, art + facts(14, 52) + bars(424, 60, 74, 40, i + 1) + f"<text x='424' y='122' font-family='Noto Sans' font-size='7.2' fill='#efece2' stroke='#0008' stroke-width='.4'>{small[:26]}</text><text x='424' y='133' font-family='Noto Sans' font-size='7.2' fill='#efece2' stroke='#0008' stroke-width='.4'>{small[26:52]}</text>"); box(WRAPS[n], bg, b + "".join(t(*q[:7], q[7]) for q in tx))
    S = SMALL
    box(S["towel_tag"], "#f3eee2", t(128, 44, "Loosely Yours", 30, "#0e5a4a", SF, 800) + t(128, 84, "BATH TOWEL", 20, "#444", F, 700, "letter-spacing:4px") + t(128, 120, "100% cotton, 40% absorbent", 14, "#666", F, 500)); box(S["tote_label"], "#0e5a4a", svg(256, 160, "<g transform='translate(18 14)'>" + store_svg("wordmark(p, 0, 42, 28, w=220)", 220, 56) + "</g>") + t(128, 92, "STORAGE TOTE 18 GAL", 17, "#f2762e", F, 800) + t(128, 126, "holds most of your problems", 13, "#f3eee2", F, 500))
    box(S["hose_card"], "#2f7a3a", svg(320, 256, "<circle cx='160' cy='150' r='86' fill='none' stroke='#8fce5a' stroke-width='16'/><circle cx='160' cy='150' r='58' fill='none' stroke='#8fce5a' stroke-width='14'/>") + t(160, 42, "Kink Free", 46, "#fff", SF, 900) + t(160, 150, "50 ft", 30, "#fff", F, 900) + t(160, 236, "mostly", 18, "#d7f0b8", SF, 600, "font-style:italic"))
    box(S["glove_card"], "#d8a51d", svg(224, 256, "<rect x='0' y='0' width='224' height='70' fill='#1c1d1f'/>") + t(112, 36, "GRIP CHECK", 28, "#f2c23a", F, 900) + t(112, 130, "WORK", 52, "#1c1d1f", F, 900) + t(112, 180, "GLOVES", 44, "#1c1d1f", F, 900) + t(112, 228, "one pair, eventually", 14, "#1c1d1f", F, 600))
    box(S["petcan"], "linear-gradient(180deg,#e9d8b0,#c99a4a)", svg(512, 160, "<rect x='0' y='116' width='512' height='44' fill='#6a2f16'/>" + bars(420, 30, 74, 40, 31)) + t(256, 54, "Chow, Finally", 44, "#6a2f16", SF, 900) + t(256, 138, "TENDER CHUNKS IN GRAVY FOR DOGS", 19, "#f6ecd2", F, 800, "letter-spacing:1px"))
    box(S["washer"], "linear-gradient(180deg,#1f6fae,#0d3a66)", svg(480, 320, "<path d='M70 236 A180 150 0 0 1 410 236' fill='none' stroke='#8fd0f2' stroke-width='20'/><path d='M240 236 L352 128' stroke='#f3eee2' stroke-width='9'/>") + t(240, 70, "Clear Conscience", 50, "#fff", F, 900, "letter-spacing:-2px") + t(240, 262, "WINDSHIELD WASHER FLUID", 22, "#ffd34a", F, 800) + t(240, 292, "-20 °F   1 GAL   do not drink, Kevin", 18, "#d7ecf8", F, 600))
    box(S["leash_card"], "#b52a52", svg(256, 320, "<circle cx='128' cy='40' r='13' fill='#1a1a1a'/><path d='M60 210 C60 120 196 120 196 210' fill='none' stroke='#fff' stroke-width='10'/>") + t(128, 96, "Lead On", 46, "#fff", SF, 900) + t(128, 246, "DOG LEASH", 26, "#ffd9e3", F, 900) + t(128, 284, "who walks whom?", 16, "#ffd9e3", F, 600)); box(S["mat_wrap"], "#2b2d30", t(128, 56, "Mud Room", 38, "#f2762e", F, 900) + t(128, 104, "CAR FLOOR MATS", 20, "#e9e6dc", F, 800))
    box(S["filter_box"], "#e06a26", svg(256, 256, "<rect x='0' y='170' width='256' height='86' fill='#1c1d1f'/><circle cx='128' cy='96' r='58' fill='#f3eee2'/><circle cx='128' cy='96' r='22' fill='#e06a26'/>") + t(128, 206, "OIL FILTER", 32, "#f3eee2", F, 900) + t(128, 236, "fits something", 16, "#f2b088", F, 600)); box(S["tool_case"], "#1c1d1f", t(128, 56, "TORQUE", 48, "#e0322a", F, 900, "letter-spacing:-1px") + t(128, 104, "132 PC TOOL SET", 20, "#e9e6dc", F, 800) + t(128, 134, "131 after the first weekend", 13, "#9a9a96", F, 500))
    box(S["pot_tag"], "#f3eee2", t(64, 60, "7.97", 40, "#a3271f", F, 900) + t(64, 104, "CLAY POT", 18, "#333", F, 800)); box(S["tee_card"], "#0e5a4a", t(112, 80, "3", 90, "#f2762e", F, 900) + t(112, 150, "PACK TEES", 28, "#f3eee2", F, 900) + t(112, 188, "one good one", 16, "#f3eee2", F, 500))
    box(S["poster_shift"], "#efe9da", svg(384, 512, "<rect x='0' y='0' width='384' height='110' fill='#0e5a4a'/><rect x='30' y='330' width='324' height='6' fill='#c9c1ac'/>") + t(192, 56, "NIGHT CREW", 48, "#f3eee2", F, 900) + t(192, 160, "Doors open 5 AM.", 30, "#222", F, 800) + t(192, 206, "Do NOT open them early.", 24, "#a3271f", F, 800) + t(192, 250, "Not even for your cousin.", 20, "#444", F, 600) + t(192, 380, "Breaker keys: ask Marlene", 22, "#222", F, 700) + t(192, 420, "Marlene: ask Doug", 20, "#444", F, 600) + t(192, 470, "THANK YOU FOR STAYING LATE", 17, "#0e5a4a", F, 900))
    rows = "".join(f"<div style='display:flex;justify-content:space-between'><span>{a}</span><span>{b}</span></div>" for a, b in (("LOUD CHIPS", "3.48"), ("BATTERIES", "9.97"), ("BATTERIES", "9.97"), ("DUCT TAPE", "4.88"), ("BANDAGES", "3.26"), ("RUSH HOUR", "2.50"), ("RUSH HOUR", "2.50"), ("TV 55IN", "298.00"), ("COUPON", "-1.00"), ("SUBTOTAL", "333.56"), ("TAX", "23.35"), ("TOTAL", "356.91"), ("CASH", "360.00"), ("CHANGE", "3.09")))
    box(S["receipt_long"], "#ecebe4", f"<div style=\"font-family:'Noto Sans Mono';font-size:8px;line-height:1.75;padding:8px 6px;color:#333\"><b>VALUE CENTER</b><br>WORTH THE TRIP<br>---------------{rows}---------------<br>THANK YOU<br>NO REFUNDS<br>NO, REALLY</div>")
    box(S["flyer_wet"], "#b3181c", svg(400, 520, "<rect x='16' y='16' width='368' height='488' fill='none' stroke='#f1e7d2' stroke-width='6'/><rect x='30' y='330' width='340' height='96' fill='#f1e7d2'/>") + t(200, 84, "ONE NIGHT ONLY", 38, "#f1e7d2", F, 900) + t(200, 190, "70%", 150, "#f1e7d2", F, 900, "letter-spacing:-8px") + t(200, 290, "OFF ALMOST ANYTHING", 29, "#f1e7d2", F, 900) + t(200, 378, "DOORS OPEN 5 AM", 36, "#b3181c", F, 900) + t(200, 464, "Value Center. Worth the trip.", 22, "#f1e7d2", F, 700))
    box(S["promo_floor"], "#f2762e", svg(432, 432, "<circle cx='216' cy='216' r='190' fill='#0e5a4a'/>") + t(216, 180, "THIS WAY TO", 34, "#f3eee2", F, 800) + t(216, 236, "SAVINGS", 72, "#f2762e", F, 900) + t(216, 290, "do not run", 24, "#f3eee2", F, 600)); box(S["lanes_open"], "#0e5a4a", t(256, 56, "PLEASE HAVE YOUR", 28, "#f3eee2", F, 700) + t(256, 108, "ITEMS READY", 56, "#f2762e", F, 900))
    box(S["kiosk_menu"], "#0b2420", t(192, 40, "How can we help?", 32, "#f3eee2", F, 800) + "".join(f"<div style='position:absolute;left:{20 + (i % 2) * 178}px;top:{76 + (i // 2) * 84}px;width:166px;height:72px;background:{c};border-radius:8px'>" + t(83, 36, s, 21, "#f3eee2", F, 800) + "</div>" for i, (s, c) in enumerate((("RETURNS", "#5a5f5d"), ("PRICE MATCH", "#5a5f5d"), ("AMMO", "#c8571a"), ("ARMOR", "#c8571a")))))
    box(S["kiosk_rules"], "#f3eee2", t(176, 40, "RETURN POLICY", 32, "#a3271f", F, 900) + "".join(t(20, 88 + i * 34, s, 17, "#333", F, 600, "", "0%") for i, s in enumerate(("1. No receipt, no return.", "2. Receipt? Still no.", "3. Opened items are yours now.", "4. Please be kind to Doug.")))); box(S["bagtag"], "#f3eee2", t(112, 60, "2 / $5", 56, "#a3271f", F, 900) + t(112, 124, "WITH CARD", 22, "#0e5a4a", F, 800))
    box(S["battery_card"], "#1c1d1f", svg(256, 320, "<circle cx='128' cy='34' r='13' fill='#0a0a0a'/><rect x='24' y='60' width='208' height='96' fill='#e0322a'/>" + "".join(f"<rect x='{38 + i * 47}' y='178' width='36' height='112' rx='6' fill='#c98a2a'/><rect x='{38 + i * 47}' y='178' width='36' height='38' rx='6' fill='#2a2b2d'/>" for i in range(4))) + t(128, 92, "Watt's Left", 40, "#fff", F, 900, "letter-spacing:-1px") + t(128, 134, "AA 4 PACK", 22, "#ffd9d2", F, 800)); box(S["bulbs_card"], "#f3d34a", svg(256, 320, "<circle cx='128' cy='34' r='13' fill='#0a0a0a'/><circle cx='128' cy='200' r='56' fill='#fff8d8'/><rect x='106' y='250' width='44' height='38' fill='#8a8a86'/>") + t(128, 90, "Dim Idea", 48, "#1c1d1f", SF, 900) + t(128, 306, "NIGHT LIGHT", 20, "#1c1d1f", F, 800))
    box(S["cables_card"], "#f3eee2", svg(256, 320, "<circle cx='128' cy='34' r='13' fill='#0a0a0a'/><path d='M60 180 C60 120 200 120 196 200 C190 280 70 280 80 210 C90 160 170 160 166 210' fill='none' stroke='#2a2b2d' stroke-width='9'/>") + t(128, 86, "Wrong Cable", 36, "#1f58a8", F, 900, "letter-spacing:-1px") + t(128, 304, "6 FT, PROBABLY USB", 18, "#333", F, 700)); box(S["pills_strip"], "#c7ccd0", svg(512, 128, "".join(f"<ellipse cx='{36 + i * 49}' cy='{36 + j * 56}' rx='17' ry='17' fill='#e8ecee' stroke='#8d9499' stroke-width='3'/>" for i in range(10) for j in range(2))))
    box(S["poly_bag"], "#f3eee2", svg(256, 256, "<g transform='translate(38 22)'>" + store_svg("store_stack(p, 0, 0, 180, 176, '#0E5A4A', '#F2762E')", 180, 176) + "</g>") + t(128, 230, "Worth the trip.", 18, "#0e5a4a", F, 600))
    for n, bg, a_, b_, c1, c2 in (("candy_a", "#5a2a12", "Last Resort", "CHOCOLATE BAR", "#f3d8a0", "#e8a13a"), ("candy_b", "#1f6fae", "Peanut Gallery", "PEANUT BAR", "#fff", "#ffd34a"), ("gum_a", "#2f9a6a", "Stick With It", "MINT GUM", "#fff", "#d8f5e2"), ("gum_b", "#d8387a", "Chew Turn", "BUBBLE GUM", "#fff", "#ffe08a")): box(S[n], bg, t(128, 54, a_, 34 if len(a_) < 14 else 29, c1, SF, 900, "font-style:italic") + t(128, 98, b_, 18, c2, F, 900, "letter-spacing:2px"))
    box(S["mag_a"], "linear-gradient(180deg,#d8b08a,#7a4a3a)", t(120, 40, "FINE.", 66, "#fff", SF, 900) + t(120, 150, "10 MEALS", 34, "#fff", F, 900) + t(120, 184, "in 10 hours", 24, "#ffe9c8", F, 700) + t(120, 270, "Is your couch judging you?", 15, "#fff", F, 700)); box(S["mag_b"], "linear-gradient(180deg,#26405e,#0d1826)", t(120, 44, "Truck?", 58, "#f2c23a", F, 900) + t(120, 160, "YES.", 70, "#fff", F, 900) + t(120, 220, "48 pages of trucks", 18, "#cfe0f0", F, 700) + t(120, 284, "Plus: a different truck", 16, "#cfe0f0", F, 600))
    img = chromium(f"<html><body style='margin:0;background:#8a8a86;width:2048px;height:2048px;position:relative'>{''.join(out)}</body></html>", 2048, 2048, "labels.png"); g = fbm(2048, 40, 77, 5)[..., None]; save("rt_labels", np.clip(img * (.9 + .12 * g), 12, 244))

# ---------------------------------------------------------------- data/materials/retail.json
MATS = dict(                                                 # name: (texture base name, extra keys)
    rt_palette=("rt_palette", dict(surface="plastic")), rt_paper=("rt_palette", dict(surface="cardboard", rough=1.0)), rt_metal=("rt_palette", dict(surface="metal")),
    rt_glow=("rt_palette", dict(surface="glass", emissive="tex/rt_palette_a", emissive_scale=5.0)), rt_trim=("rt_trim", dict(surface="metal", metal=.80)), rt_labels=("rt_labels", dict(rough=.34, surface="plastic")), rt_print=("rt_labels", dict(rough=.72, surface="cardboard", two_sided=True)),
    rt_screen=("rt_labels", dict(rough=.12, surface="glass", emissive="tex/rt_labels_a", emissive_scale=1.8)), rt_peg=("rt_peg", dict(surface="wood", uv_scale=5.0)),
    rt_shelf=("rt_shelf", dict(surface="metal")), rt_tags=("rt_tags", dict(rough=.40, surface="plastic")), rt_zinc=("rt_zinc", dict(surface="metal", metal=.80)), rt_zrust=("rt_zrust", dict(surface="metal")), rt_wire=("rt_wire", dict(mode="mask", two_sided=True, surface="metal")), rt_box=("rt_box", dict(surface="cardboard")), rt_flyer=("rt_flyer", dict(mode="mask", two_sided=True, surface="cardboard")), rt_banner=("rt_banner", dict(mode="mask", two_sided=True, surface="cardboard", sheen=.2)),
    rt_counter=(None, dict(albedo="tex/metal_brushed_a", normal="tex/metal_brushed_n", orm="tex/metal_brushed_orm", rough=1.35, metal=.70, surface="metal")),      # worn steel counter top
    rt_logo_lit=(None, dict(albedo="tex/sign_atlas_a", emissive="tex/sign_atlas_a", emissive_scale=2.2, mode="mask", rough=.4, surface="plastic")), # cut-out lettering that glows
    breaker_lever=("rt_palette", dict(surface="metal")), breaker_lamp=(None, dict(tint=[.45, .2, .04], rough=.25, metal=0, emissive_color=[1, .42, .06], emissive_scale=6.0, surface="glass")))
def materials():
    """uv_scale 5 on the pegboard: model UVs are 2 per meter, one tile is 0.1 m."""
    import json; out = {}
    for n, (t, ex) in MATS.items():
        m = {}; has = lambda s: t and os.path.exists(os.path.join(TEX, f"{t}_{s}.png"))
        if has("a"): m["albedo"] = f"tex/{t}_a"
        if has("n"): m["normal"] = f"tex/{t}_n"
        if has("orm"): m["orm"] = f"tex/{t}_orm"
        m.update(tint=[1, 1, 1], rough=1.0 if has("orm") else .5, metal=1.0 if has("orm") else 0.0, uv_scale=1.0); m.update(ex); out[n] = m
    p = os.path.join(ROOT, "data", "materials", "retail.json"); s = "{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n"; json.loads(s); open(p, "w").write(s); print("materials", len(out))

if __name__ == "__main__":
    jobs = dict(palette=palette, trim=trim, peg=peg, labels=labels); g = globals(); want = sys.argv[1:] or list(jobs)
    for w in want: g[w]()
    materials()
