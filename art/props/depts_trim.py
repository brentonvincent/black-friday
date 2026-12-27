"""Relief trim sheet for department props and vehicles: dp_trim 2048 (albedo, normal, orm). Everything is drawn as signed-distance shapes in millimeters
with a height, a color, a roughness and a metalness, so all maps agree with each other.
Run: ~/gen3d/.venv/bin/python art/props/depts_trim.py    adds its cells to art/props/depts_atlas.json"""
import json, math, os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); sys.path.insert(0, os.path.join(ROOT, "art", "textures"))
import texlib as tl
from PIL import Image, ImageDraw, ImageFont
FONT = "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"
if not os.path.exists(FONT):
    import subprocess; FONT = subprocess.run(["fc-match", "-f", "%{file}", "Liberation Sans:bold"], capture_output=True, text=True).stdout
SS = 3
class Cell:
    """w x h millimeters at k pixels per mm (final), drawn at SS times that. Colors are linear."""
    def __init__(s, w, h, k, col=(.03, .03, .032), rough=.5, metal=0.0):
        s.w, s.h, s.k = w, h, k; s.nx, s.ny = int(round(w * k)) * SS, int(round(h * k)) * SS; s.px = w / s.nx
        s.X, s.Y = np.meshgrid((np.arange(s.nx, dtype=np.float32) + .5) * s.px, (np.arange(s.ny, dtype=np.float32) + .5) * h / s.ny); s.a = np.empty((s.ny, s.nx, 3), np.float32); s.a[:] = col
        s.z = np.zeros((s.ny, s.nx), np.float32); s.r = np.full_like(s.z, rough); s.m = np.full_like(s.z, metal)
    # signed distances, negative inside
    def rr(s, x, y, w, h, r=0): qx = np.abs(s.X - x - w / 2) - w / 2 + r; qy = np.abs(s.Y - y - h / 2) - h / 2 + r; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    def ci(s, x, y, r): return np.hypot(s.X - x, s.Y - y) - r
    def el(s, x, y, a, b): d = np.hypot((s.X - x) / a, (s.Y - y) / b); return (d - 1) * min(a, b)
    def seg(s, x0, y0, x1, y1, r):
        dx, dy = x1 - x0, y1 - y0; t = np.clip(((s.X - x0) * dx + (s.Y - y0) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1); return np.hypot(s.X - x0 - t * dx, s.Y - y0 - t * dy) - r
    def path(s, P, r): d = None; [d := (q if d is None else np.minimum(d, q)) for q in (s.seg(*P[i], *P[i + 1], r) for i in range(len(P) - 1))]; return d
    def poly(s, P):
        d = np.full_like(s.z, 1e9); inside = np.zeros(s.z.shape, bool)
        for i in range(len(P)):
            (ax, ay), (bx, by) = P[i], P[(i + 1) % len(P)]; d = np.minimum(d, s.seg(ax, ay, bx, by, 0)); c = (ay > s.Y) != (by > s.Y); inside ^= c & (s.X < (bx - ax) * (s.Y - ay) / ((by - ay) if abs(by - ay) > 1e-9 else 1e-9) + ax)
        return np.where(inside, -d, d)
    def ngon(s, x, y, r, n, rot=0): return s.poly([(x + r * math.cos(rot + 2 * math.pi * i / n), y + r * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)])
    def put(s, d, col=None, rough=None, metal=None, up=0.0, bev=1.0, base=None, soft=0.0, op=1.0):
        """Fills the shape. up = height change in mm with a rounded edge bev mm wide; base = set the ground level inside the shape first (cuts a pocket)."""
        c = np.clip(.5 - d / max(s.px, soft), 0, 1) * op; k = c[..., None]
        if col is not None: s.a = s.a * (1 - k) + np.asarray(col, np.float32) * k
        if rough is not None: s.r = s.r * (1 - c) + rough * c
        if metal is not None: s.m = s.m * (1 - c) + metal * c
        if base is not None: s.z = s.z * (1 - c) + base * c
        if up:
            t = np.clip(-d / bev, 0, 1); s.z = s.z + up * np.sqrt(np.maximum(1 - (1 - t) ** 2, 0)) * (d < 0)
        return s
    def dome(s, d, r, up): t = np.clip(-d / r, 0, 1); s.z = s.z + up * np.sqrt(np.maximum(1 - (1 - t) ** 2, 0)) * (d < 0)
    def text(s, x, y, size, t, col, rough=None, metal=None, up=0.0, anchor="mm"):
        im = Image.new("L", (s.nx, s.ny), 0); ImageDraw.Draw(im).text((x / s.px, y / s.px), t, font=ImageFont.truetype(FONT, max(4, int(size / s.px))), fill=255, anchor=anchor); c = np.asarray(im, np.float32) / 255; k = c[..., None]; s.a = s.a * (1 - k) + np.asarray(col, np.float32) * k
        if rough is not None: s.r = s.r * (1 - c) + rough * c
        if metal is not None: s.m = s.m * (1 - c) + metal * c
        if up: s.z += cv2.GaussianBlur(c, (0, 0), .35 / s.px) * up
        return s
    def mulcol(s, f): s.a *= f[..., None] if f.ndim == 2 else f
    def done(s, dirt=.35, seed=0, wear=.25):
        """Adds grime in recesses, scratches on raised edges, shrinks to final size; returns albedo, normal, orm."""
        H, W = s.z.shape; bl = lambda a, r: cv2.GaussianBlur(a, (0, 0), r / s.px, borderType=cv2.BORDER_REPLICATE); occ = np.zeros_like(s.z)
        for r in (.8, 2.5, 7): occ += np.clip((bl(s.z, r) - s.z) / r, 0, 1)
        ao = np.exp(-1.5 * occ); edge = np.clip((s.z - bl(s.z, .8)) / .5, 0, 1); g = np.random.default_rng(seed); n = cv2.resize(g.random((max(3, H // 48), max(3, W // 48))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * .6 + cv2.resize(g.random((max(3, H // 12), max(3, W // 12))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * .4
        dk = np.clip((1 - ao) * 1.3, 0, 1) * dirt * (.5 + n); s.a = s.a * (1 - dk[..., None]) + np.array([.035, .03, .025], np.float32) * dk[..., None]; s.r = np.clip(s.r + dk * .35 + (n - .5) * .12, .04, 1)
        w = np.clip(edge * wear * (n * 2 - .5), 0, 1) * (s.m < .5); s.a = s.a * (1 - w[..., None]) + np.array([.30, .29, .28], np.float32) * w[..., None]
        gx = cv2.Scharr(s.z, cv2.CV_32F, 1, 0, borderType=cv2.BORDER_REPLICATE) / 32 / s.px; gy = cv2.Scharr(s.z, cv2.CV_32F, 0, 1, borderType=cv2.BORDER_REPLICATE) / 32 / s.px; v = np.stack([-gx, gy, np.ones_like(gx)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True)
        sh = lambda a: cv2.resize(a, (W // SS, H // SS), interpolation=cv2.INTER_AREA); v = sh(v); v /= np.linalg.norm(v, axis=-1, keepdims=True); return sh(s.a), v, np.stack([sh(ao), sh(s.r), sh(s.m)], -1)

BLK, DRK, GRY, WHT = (.012, .012, .013), (.03, .031, .033), (.16, .162, .165), (.62, .61, .58); CHR = dict(col=(.62, .625, .63), rough=.12, metal=1); STL = dict(col=(.45, .45, .44), rough=.34, metal=1)
CELLS = {}
def cell(f): CELLS[f.__name__] = f; return f

@cell
def tr_kb():
    c = Cell(310, 210, 2, (.33, .335, .34), .38, .85); c.put(c.rr(16, 12, 278, 104, 4), BLK, .6, 0, base=-.8); r = np.random.default_rng(3)
    rows = [(14, [18] * 14 + [26]), (18, [18] * 13 + [28]), (18, [28] + [18] * 13), (18, [32] + [18] * 11 + [32]), (18, [42] + [18] * 10 + [40]), (18, [18, 18, 18, 22, 96, 22, 18, 18, 18, 18])]; y = 15
    for hh, ws in rows:
        f = 270 / (sum(ws)); x = 20
        for w in ws: w *= f; c.put(c.rr(x + .8, y + .8, w - 1.6, hh * .92 - 1.6, 1.6), (.022, .022, .024), .55, 0, base=.2, up=.55, bev=.7); (w < 24 and hh > 15) and c.put(c.rr(x + w / 2 - 1.6, y + hh * .4 - 2, 3.2, 4, .5), (.3, .3, .3), op=.8); x += w
        y += hh * .92
    c.put(c.rr(105, 126, 100, 70, 3), (.30, .305, .31), .22, .85, base=-.35); c.put(np.abs(c.rr(105, 126, 100, 70, 3)) - .35, (.08, .08, .08), base=-.6)
    for x in (30, 255): c.put(c.rr(x, 160, 34, 16, 1), (.75, .4, .1) if x < 100 else (.05, .2, .16), .4, 0)
    return c
@cell
def tr_headlamp():
    c = Cell(420, 170, 1.2, (.02, .021, .023), .3, 0); c.put(c.rr(0, 0, 420, 170, 0), (.03, .032, .035), .25, .3, base=-12)
    for i in range(24): c.put(c.rr(6 + i * 17.3, 118, 14.5, 44, 2), (.05, .052, .056), .22, .6, base=-11, up=5, bev=8)
    for x, rr in ((118, 46), (238, 46)):
        c.put(c.ci(x, 62, rr + 9), **CHR, base=-14, up=8, bev=9); c.put(c.ci(x, 62, rr), (.02, .02, .022), .3, 0, base=-14); c.put(c.ci(x, 62, rr - 5), (.10, .115, .13), .05, .85, base=-14); c.dome(c.ci(x, 62, rr - 5), rr - 5, 15); c.put(np.abs(c.ci(x, 62, rr - 5)) - .8, (.35, .36, .38), .2, 1); c.put(c.ci(x - 12, 48, 7), (.42, .45, .5), .06, .5, op=.6, soft=6)
    c.put(c.path([(24, 104), (300, 104), (392, 40)], 5), (.78, .80, .82), .2, 0, base=-6, up=4, bev=5); c.put(c.path([(24, 104), (300, 104), (392, 40)], 7.5), None, None, None); c.put(c.rr(330, 74, 70, 34, 6), (.75, .30, .05), .22, .2, base=-9, up=4, bev=6)
    for i in range(9): c.put(c.rr(334 + i * 7.6, 77, 5.6, 28, 1), (.85, .36, .07), .16, .3, up=2, bev=3)
    return c
@cell
def tr_taillamp():
    c = Cell(400, 170, 1.2, (.17, .012, .010), .14, 0); c.put(c.rr(0, 0, 400, 170, 0), (.15, .010, .009), .13, 0, base=-3)
    for i in range(40): c.put(c.rr(i * 10, 4, 8.6, 104, 2), (.23, .015, .012), .12, .15, base=-3, up=2.4, bev=4.3)
    c.put(c.path([(14, 56), (360, 56), (386, 26)], 9), (.42, .03, .022), .1, 0, base=1, up=3.5, bev=9); c.put(c.rr(8, 116, 176, 46, 5), (.42, .43, .44), .12, .55, base=-4)
    for i in range(16): c.put(c.rr(12 + i * 10.6, 119, 8.8, 40, 1.5), (.55, .56, .57), .1, .6, base=-4, up=2, bev=4)
    c.put(c.rr(194, 116, 198, 46, 5), (.55, .19, .03), .13, .1, base=-4)
    for i in range(18): c.put(c.rr(198 + i * 10.6, 119, 8.8, 40, 1.5), (.65, .24, .04), .11, .1, base=-4, up=2, bev=4)
    return c
@cell
def tr_grille():
    c = Cell(800, 240, .8, (.006, .006, .007), .8, 0)
    for j in range(-1, 14):
        for i in range(-1, 36):
            x, y = i * 24 + (12 if j % 2 else 0), j * 20.8; c.put(np.abs(c.ngon(x, y, 12.6, 6, math.pi / 6)) - 1.6, (.02, .021, .022), .42, 0, base=-6, up=5, bev=1.6)
    for y in (62, 122, 182): c.put(c.rr(-10, y - 9, 820, 18, 8), (.028, .029, .031), .25, 0, base=0, up=10, bev=9); c.put(c.rr(-10, y - 9, 820, 3, 1.5), (.55, .555, .56), .14, 1)
    return c
@cell
def tr_lampround():
    c = Cell(200, 200, 1.2, (.05, .05, .052), .5, 0); c.put(c.ci(100, 100, 98), **CHR, base=0, up=8, bev=10); c.put(c.ci(100, 100, 84), (.35, .36, .37), .1, 1, base=-6); c.dome(c.ci(100, 100, 84), 84, 16)
    for i in range(-7, 8): c.put(np.maximum(c.rr(100 + i * 11 - 4.6, 10, 9.2, 180, 2), c.ci(100, 100, 82)), None, up=1.4, bev=4.6)
    k = c.ci(100, 100, 84) > 0; c.z[k] = np.minimum(c.z[k], 8); c.put(np.abs(c.ci(100, 100, 86)) - 2, (.02, .02, .02), .6, 0, base=2); c.put(c.ci(100, 100, 17), (.62, .63, .62), .2, .2); return c
@cell
def tr_ctrl():
    c = Cell(200, 260, 1.2, (.55, .54, .50), .42, 0); c.put(np.abs(c.rr(3, 3, 194, 254, 8)) - 1, (.3, .3, .28), base=-1)
    for x in (12, 188):
        for y in (12, 248): c.put(c.ci(x, y, 5), **STL, up=2, bev=3); c.put(c.seg(x - 3, y, x + 3, y, .7), BLK, .8, 0, base=.6)
    c.put(c.rr(24, 26, 152, 62, 4), BLK, .2, 0, base=-1.5)
    for (x, y, col, t) in ((60, 128, (.03, .22, .06), "UP"), (140, 128, (.03, .03, .032), "DOWN")): c.put(c.ci(x, y, 24), **STL, up=3, bev=3); c.put(c.ci(x, y, 18), col, .3, 0, base=2, up=6, bev=7); c.text(x, y + 36, 12, t, BLK)
    c.put(c.ci(68, 208, 34), (.75, .52, .02), .45, 0, up=1, bev=1); c.put(c.ci(68, 208, 26), (.45, .012, .010), .28, 0, base=1, up=16, bev=12); c.text(68, 208, 11, "STOP", WHT); c.put(c.ci(146, 206, 17), **STL, up=4, bev=4); c.put(c.rr(143.5, 194, 5, 24, 1), BLK, .7, 0, base=1); return c
@cell
def tr_louver():
    c = Cell(400, 200, 1, (.2, .2, .2), .45, .3)
    for i in range(9): c.put(c.rr(20, 14 + i * 20, 360, 13, 5), (.012, .012, .013), .8, 0, base=-7); c.put(c.rr(20, 11.5 + i * 20, 360, 7, 3), (.22, .22, .22), .42, .3, base=1.5, up=3, bev=3)
    return c
@cell
def tr_outlet():
    c = Cell(320, 60, 1.5, (.55, .54, .50), .4, 0)
    for i in range(5):
        x = 44 + i * 52; c.put(c.rr(x - 19, 12, 38, 36, 9), (.60, .59, .55), .35, 0, base=-.6)
        for dx in (-7, 7): c.put(c.rr(x + dx - 1.4, 20, 2.8, 10, .6), BLK, .8, 0, base=-5)
        c.put(c.ci(x, 38, 3.2), BLK, .8, 0, base=-5)
    c.put(c.rr(296, 20, 14, 20, 2), (.5, .03, .02), .3, 0, up=2.5, bev=4); return c
@cell
def tr_speaker():
    c = Cell(400, 50, 1.5, (.022, .022, .023), .62, 0)
    for j in range(17):
        for i in range(134): c.put(c.ci(i * 3 + (1.5 if j % 2 else 0), j * 3 + 1, .95), (.004, .004, .004), .9, 0, base=-1) if False else None
    ph = (np.cos(c.X * 2 * math.pi / 3) * np.cos(c.Y * 2 * math.pi / 3) > .25); c.a[ph] = (.004, .004, .0045); c.z[ph] = -1; c.r[ph] = .9; return c
@cell
def tr_camera():
    c = Cell(130, 92, 2, (.018, .018, .019), .62, 0); g = np.random.default_rng(2); n = cv2.GaussianBlur(g.random(c.z.shape).astype(np.float32), (0, 0), 3) - .5; c.z += n * 2.2; c.put(c.rr(0, 0, 130, 22, 0), (.024, .024, .025), .4, 0, base=1); c.put(c.rr(46, 0, 40, 24, 3), (.02, .02, .021), .36, 0, base=1, up=3, bev=4); c.text(66, 13, 8, "SNAP 24", (.6, .6, .58)); c.put(c.rr(4, 26, 24, 62, 8), (.014, .014, .015), .7, 0, base=1, up=5, bev=10); c.put(c.ci(112, 11, 4), (.5, .06, .03), .2, 0); return c
@cell
def tr_lens():
    c = Cell(80, 80, 2, (.02, .02, .021), .5, 0); c.put(c.ci(40, 40, 39), (.02, .02, .022), .35, 0, up=3, bev=3); c.put(np.abs(c.ci(40, 40, 33)) - 1, (.55, .5, .3), .3, 1); c.put(c.ci(40, 40, 30), (.012, .012, .016), .08, 0, base=-6); c.dome(c.ci(40, 40, 26), 26, 7)
    for r, col in ((25, (.05, .02, .06)), (18, (.02, .04, .07)), (10, (.01, .012, .02))): c.put(c.ci(40, 40, r), col, .04, .4)
    c.put(c.ci(32, 30, 4), (.35, .35, .42), .04, .3, op=.7, soft=3); return c
@cell
def tr_dash():
    c = Cell(1400, 300, .45, (.018, .018, .019), .62, 0); c.put(c.rr(0, 0, 1400, 120, 0), (.02, .02, .021), .7, 0, up=10, bev=30); c.put(c.rr(230, 36, 330, 96, 30), BLK, .3, 0, base=-20); c.put(c.rr(620, 40, 220, 130, 10), (.01, .01, .012), .12, 0, base=2)
    for x in (640, 700, 760): c.put(c.ci(x + 30, 210, 22), (.03, .03, .032), .4, 0, base=0, up=14, bev=8)
    for x in (60, 150, 880, 1240): c.put(c.rr(x, 50, 80, 56, 8), (.03, .03, .031), .5, 0, base=0); [c.put(c.rr(x + 6, 56 + i * 11, 68, 6, 2), BLK, .8, 0, base=-10) for i in range(4)]
    c.put(c.rr(980, 130, 320, 120, 14), (.02, .02, .021), .6, 0, base=0, up=8, bev=16); return c
@cell
def tr_hub():
    c = Cell(200, 200, 1.2, (.40, .405, .41), .3, .9); c.put(c.ci(100, 100, 100), (.40, .405, .41), .28, .9, base=0); c.put(np.abs(c.ci(100, 100, 82)) - 2, (.05, .05, .05), .6, .3, base=-2)
    for i in range(5): a = math.radians(90 + 72 * i); x, y = 100 + 57 * math.cos(a), 100 + 57 * math.sin(a); c.put(c.ci(x, y, 16), (.03, .03, .03), .7, .2, base=-8); c.put(c.ngon(x, y, 11.5, 6, a), **CHR, base=-7, up=7, bev=4)
    c.put(c.ci(100, 100, 31), (.02, .02, .021), .3, 0, base=1, up=4, bev=5); c.put(np.abs(c.ci(100, 100, 21)) - 1.2, (.5, .5, .5), .2, 1); return c
@cell
def tr_kick():
    c = Cell(800, 140, .8, (.03, .031, .033), .5, .2)
    for i in range(50): c.put(c.rr(12 + i * 15.6, 22, 8.4, 96, 4), (.005, .005, .005), .9, 0, base=-6)
    return c
@cell
def tr_cardpad():
    c = Cell(80, 170, 2, (.02, .02, .022), .45, 0); c.put(c.rr(2, 2, 76, 166, 9), (.026, .026, .028), .42, 0, up=2, bev=4); c.put(c.rr(9, 10, 62, 58, 3), BLK, .1, 0, base=.6)
    for i, t in enumerate("123456789"): x, y = 22 + (i % 3) * 18, 82 + (i // 3) * 15; c.put(c.rr(x - 7.5, y - 5.5, 15, 11, 2.5), (.07, .072, .075), .5, 0, up=1.6, bev=2.5); c.text(x, y, 7, t, (.7, .7, .68))
    for i, col in enumerate(((.42, .02, .015), (.55, .36, .02), (.03, .28, .06))): c.put(c.rr(14.5 + i * 18, 122, 15, 11, 2.5), col, .45, 0, up=1.6, bev=2.5)
    c.put(c.rr(18, 156, 44, 3, 1), BLK, .8, 0, base=-4); return c
@cell
def tr_chainring():
    c = Cell(200, 200, 1.28, (.01, .01, .01), .8, 0); a = np.arctan2(c.Y - 100, c.X - 100); r = np.hypot(c.X - 100, c.Y - 100); d = r - (93 + 4.5 * np.cos(a * 44)); c.put(d, (.36, .36, .36), .3, 1, base=0, up=2, bev=2)
    for i in range(5): q = math.radians(72 * i + 18); c.put(c.ci(100 + 56 * math.cos(q), 100 + 56 * math.sin(q), 24), BLK, .8, 0, base=-4); c.put(c.ci(100 + 26 * math.cos(q), 100 + 26 * math.sin(q), 5), **CHR, up=2, bev=2)
    c.put(c.ci(100, 100, 15), **CHR, up=4, bev=4); return c
@cell
def tr_tray():
    """Foam tray with sockets and wrenches, for the open tool drawer."""
    c = Cell(500, 300, 1.05, (.016, .016, .017), .92, 0)
    for j in range(2):
        for i in range(13): x, y, q = 28 + i * 37, 34 + j * 46, 9 + i * .7; c.put(c.ci(x, y, q + 3), (.35, .10, .02), .9, 0, base=-6); c.put(c.ci(x, y, q), **CHR, base=0, up=3, bev=3); c.put(c.ngon(x, y, q * .62, 6), BLK, .6, .5, base=-9)
    for i in range(8):
        x = 40 + i * 58; L = 120 + i * 8 - 40; g = 2.8 + i * .35; c.put(np.minimum(c.seg(x, 130, x, 130 + L, g + 3), np.minimum(c.ci(x, 130, g * 2.6 + 2.5), c.ci(x, 130 + L, g * 2.6 + 2.5))), (.35, .10, .02), .9, 0, base=-6)
        d = np.minimum(c.seg(x, 130, x, 130 + L, g), np.minimum(c.ci(x, 130, g * 2.6), c.ci(x, 130 + L, g * 2.6))); c.put(d, **CHR, base=-3, up=4, bev=3); c.put(c.ngon(x, 130 + L, g * 1.5, 6), (.35, .10, .02), .9, 0, base=-6); c.put(c.rr(x - g * 1.1, 130 - g * 3.4, g * 2.2, g * 3.6, 1), (.35, .10, .02), .9, 0, base=-6)
    return c
@cell
def tr_engine():
    c = Cell(1200, 800, .5, (.012, .012, .012), .8, 0); rn = np.random.default_rng(4)
    c.put(c.rr(330, 220, 520, 330, 40), (.025, .025, .027), .45, 0, base=0, up=40, bev=30); [c.put(c.rr(370 + i * 110, 250, 70, 270, 20), None, up=14, bev=14) for i in range(4)]; c.text(590, 390, 44, "V-ISH 6", (.35, .35, .35), .4, 0, 3)
    c.put(c.rr(930, 90, 210, 170, 10), (.02, .02, .021), .5, 0, base=0, up=60, bev=12); [c.put(c.ci(x, 130, 14), col, .4, 1, up=14, bev=6) for x, col in ((970, (.3, .3, .3)), (1100, (.4, .12, .08)))]; c.put(c.rr(960, 170, 150, 66, 4), (.6, .5, .05), .5, 0); c.text(1035, 203, 34, "12 V", BLK)
    c.put(c.ci(170, 170, 78), (.022, .022, .024), .5, 0, base=0, up=30, bev=18); c.put(c.rr(80, 540, 170, 140, 24), (.50, .50, .42), .35, 0, base=0, up=40, bev=20); c.put(c.ci(165, 600, 30), (.02, .02, .4), .4, 0, up=14, bev=8); c.put(c.rr(940, 560, 180, 120, 20), (.40, .24, .10), .3, 0, base=0, up=36, bev=20); c.put(c.ci(1030, 600, 28), BLK, .5, 0, up=14, bev=8)
    for P, r, col in (([(250, 170), (420, 120), (700, 130), (900, 180)], 22, (.02, .02, .02)), ([(260, 620), (420, 640), (560, 600), (700, 640), (930, 620)], 16, (.018, .018, .018)), ([(170, 250), (150, 400), (170, 530)], 13, (.25, .05, .03)), ([(850, 300), (930, 330), (980, 420), (1000, 560)], 14, (.02, .02, .02)), ([(850, 460), (900, 500), (1140, 500)], 8, (.35, .2, .02))): c.put(c.path(P, r), col, .6, 0, base=6, up=r, bev=r)
    c.put(c.rr(0, 710, 1200, 90, 0), (.09, .09, .09), .5, .6, base=0, up=30, bev=16); [c.put(c.ci(60 + i * 180, 755, 9), **STL, up=6, bev=4) for i in range(7)]; c.put(c.rr(0, 0, 1200, 40, 0), (.02, .02, .02), .8, 0, base=0, up=20, bev=20); return c
@cell
def tr_under():
    """Underside of a car, nose to the left: floor pans, tunnel, tank, heat shields. Pipes and axles are real geometry."""
    c = Cell(4000, 1500, .22, (.022, .022, .022), .8, 0); [c.put(c.rr(1050 + i * 210, y, 150, 420, 30), (.024, .024, .023), .8, 0, up=12, bev=14) for i in range(8) for y in (150, 930)]; c.put(c.rr(900, 640, 2000, 220, 60), (.20, .20, .19), .5, .7, base=-60, up=0); [c.put(c.rr(920 + i * 60, 650, 26, 200, 8), None, up=8, bev=10) for i in range(32)]
    c.put(c.rr(120, 260, 760, 980, 70), (.03, .03, .031), .5, .3, base=0, up=60, bev=50); c.put(c.rr(300, 420, 380, 420, 40), (.12, .12, .118), .5, .7, up=40, bev=30); c.put(c.ci(480, 960, 90), (.02, .02, .021), .5, 0, up=40, bev=30); c.put(c.rr(2920, 220, 620, 620, 90), (.028, .028, .03), .5, 0, base=0, up=70, bev=60); c.put(c.rr(3560, 900, 380, 460, 60), (.03, .03, .031), .6, 0, base=0, up=40, bev=40)
    for y in (90, 1410): c.put(c.rr(900, y - 26, 2050, 52, 10), (.03, .03, .031), .6, 0, up=26, bev=10)
    c.put(c.path([(700, 300), (1000, 560), (2900, 590)], 9), (.1, .1, .1), .4, .8, up=9, bev=9); c.put(c.path([(700, 330), (1010, 590), (2900, 612)], 7), (.12, .06, .03), .5, .8, up=7, bev=7); return c
@cell
def tr_radiator():
    c = Cell(400, 200, 1, (.10, .10, .10), .45, .8); c.z += np.where((c.Y % 14) < 4, 2.0, 0) + np.where((c.X % 4) < 1.4, 1.0, -1.5); c.a[(c.Y % 14 >= 4) & (c.X % 4 >= 1.4)] = (.008, .008, .008); return c
@cell
def tr_marker():
    """Lamp lenses side by side: red, amber, white."""
    c = Cell(300, 60, 1.28, BLK, .5, 0)
    for i, col in enumerate(((.30, .012, .010), (.62, .21, .02), (.55, .56, .56))): c.put(c.rr(3 + i * 100, 3, 94, 54, 10), col, .14, .1, base=0, up=8, bev=14); [c.put(c.rr(8 + i * 100 + j * 7.2, 8, 5.4, 44, 1.5), None, up=1.6, bev=2.7) for j in range(12)]
    return c
@cell
def tr_bolts():
    c = Cell(400, 50, 1.28, (.30, .30, .295), .45, .9)
    for i in range(8): c.put(c.ci(25 + i * 50, 25, 20), **STL, up=2, bev=2); c.put(c.ngon(25 + i * 50, 25, 14, 6, i * .5), **STL, up=8, bev=2.5); c.put(np.abs(c.ci(25 + i * 50, 25, 9)) - .5, (.2, .2, .2), up=-.6, bev=.5)
    return c
@cell
def tr_zip():
    c = Cell(500, 20, 1.28, (.02, .02, .021), .85, 0); [c.put(c.rr(i * 4, 7 + (i % 2) * 1.5, 2.6, 5, .6), (.35, .35, .34), .3, 1, up=1.2, bev=.8) for i in range(126)]; return c

def main():
    size = 2048; A = np.full((size, size, 3), .03, np.float32); N = np.zeros((size, size, 3), np.float32); N[..., 2] = 1; O = np.zeros((size, size, 3), np.float32); O[...] = (1, .6, 0); path = os.path.join(HERE, "depts_atlas.json"); atlas = json.load(open(path)) if os.path.exists(path) else {}
    made = []
    for i, (n, f) in enumerate(CELLS.items()): c = f(); made.append((n, c.w, c.h, *c.done(seed=i))); print("drew", n, made[-1][3].shape, flush=True)
    made.sort(key=lambda t: -t[3].shape[0]); x = y = 8; shelf = 0                            # simple shelf packing with an 8 pixel gutter filled by the cell's own border
    for n, w, h, a, nn, o in made:
        H, W = a.shape[:2]
        if x + W + 8 > size: x = 8; y += shelf + 16; shelf = 0
        assert y + H + 8 <= size, (n, "does not fit"); p = 8; pad = lambda q: cv2.copyMakeBorder(q, p, p, p, p, cv2.BORDER_REPLICATE)
        for S, q in ((A, a), (N, nn), (O, o)): S[y - p:y + H + p, x - p:x + W + p] = pad(q)
        atlas[n] = dict(sheet="dp_trim", rect=[x, y, W, H], m=[w / 1000, h / 1000]); shelf = max(shelf, H); x += W + 16
    print("used height", y + shelf); tl.save("dp_trim", A, N, O[..., 0], O[..., 1], O[..., 2]); json.dump(atlas, open(path, "w"), indent=0)
if __name__ == "__main__": main()
