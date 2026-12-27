"""Images that only the building needs: tree and house silhouettes, worn road paint, chain-link, wall grime and a sheet of floor and wall stains.
Run: ~/gen3d/.venv/bin/python art/map/textures.py [names...]   ->  art/out/tex/arch_*.png and art/map/decals.json (name -> [x, y, w, h] pixels, natural width and height in meters)"""
import json, math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.normpath(os.path.join(HERE, "..", "out", "tex"))
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def save(name, a): a = np.clip(a, 0, 1); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(os.path.join(TEX, name + ".png"), optimize=True); print(name, a.shape)
def noise(h, w, cells, seed, wcells=None):
    """Smooth tileable noise -1..1."""
    r = np.random.default_rng(seed); cy, cx = cells, wcells or cells; g = r.uniform(-1, 1, (cy, cx)); g = np.pad(g, 3, mode="wrap"); k = cv2.resize(g, ((cx + 6) * 16 if w // cx > 16 else max(1, (cx + 6) * max(1, w // cx)), (cy + 6) * 16 if h // cy > 16 else max(1, (cy + 6) * max(1, h // cy))), interpolation=cv2.INTER_CUBIC)
    sy, sx = k.shape[0] / (cy + 6), k.shape[1] / (cx + 6); ys = (np.arange(h) / h * cy + 3) * sy; xs = (np.arange(w) / w * cx + 3) * sx; return cv2.remap(k.astype(np.float32), np.broadcast_to(xs[None].astype(np.float32), (h, w)), np.broadcast_to(ys[:, None].astype(np.float32), (h, w)), cv2.INTER_LINEAR)
def fbm(h, w, cells, seed, octs=6, gain=.5, wcells=None):
    a = np.zeros((h, w), np.float32); g = 1.0; t = 0
    for i in range(octs):
        c, wc = cells * 2 ** i, (wcells or cells) * 2 ** i
        if c > h // 2 or wc > w // 2: break
        a += g * noise(h, w, c, seed + i * 17, wc); t += g; g *= gain
    return a / t

MOON = (-21.0, 19.5)                                       # where the moon hangs: yaw (degrees, negative = east of north) and height
def sky():
    """Storm clouds, one full turn (u) by 0-90 degrees of height (v, horizon at the bottom). u = 0 looks north and grows towards the west like the game's yaw."""
    H, W = 768, 3072; u, v = np.meshgrid((np.arange(W) + .5) / W * math.tau, (1 - (np.arange(H) + .5) / H) * math.pi / 2); dx, dy, dz = -np.sin(u) * np.cos(v), np.sin(v), -np.cos(u) * np.cos(v)
    N = 2048; big = fbm(N, N, 4, 5, 9, .55); warp = fbm(N, N, 3, 77, 6); k = 1 / (dy + .16); px, pz = dx * k, dz * k
    def layer(img, scale, ox): return cv2.remap(img, ((px * scale + ox) % 1 * N).astype(np.float32), ((pz * scale + ox * .37) % 1 * N).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    w = layer(warp, .06, .2); c = cv2.remap(big, (((px * .085 + .13 + w * .05) % 1) * N).astype(np.float32), (((pz * .085 + .4 + w * .06) % 1) * N).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); fine = layer(big, .26, .61); d = c * .8 + fine * .28
    cover = sm(-.30, .34, d); thick = sm(-.05, .55, d)
    my, me = math.radians(MOON[0]), math.radians(MOON[1]); m = np.array([-math.sin(my) * math.cos(me), math.sin(me), -math.cos(my) * math.cos(me)]); ang = np.degrees(np.arccos(np.clip(dx * m[0] + dy * m[1] + dz * m[2], -1, 1)))
    glow = 1.0 * np.exp(-(ang / 4.0) ** 1.2) + .30 * np.exp(-(ang / 14.0)) + .06 * np.exp(-(ang / 45.0)); edge = np.clip(1 - np.abs(d - .02) / .22, 0, 1) ** 2
    night = np.array([.010, .0135, .021]); cloud = np.array([.030, .036, .047]); moonc = np.array([.62, .74, .95]); town = np.array([.105, .072, .046]); hz = np.exp(-np.degrees(v) / 9.0)[..., None]
    a = night * (1 - cover[..., None]) + cloud * (cover * (1.12 - .75 * thick))[..., None] + moonc * (glow * (.10 + .62 * edge * cover + .30 * (1 - thick)) * .62)[..., None] + town * hz * (.45 + .4 * cover[..., None]); a *= (1 + .1 * fine[..., None])
    a = np.clip(srgb(a * 2.2), 0, 1); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(os.path.join(HERE, "preview_sky.png"), optimize=True)      # only for the Blender pictures: the game draws its own sky
def treeline():
    """160 m of horizon in two pictures that run on into each other: bare trees, conifers, a gas station, warehouses, houses, a water tower, poles. Black shapes on transparent; two more images hold the few lit windows and signs."""
    S, LEN = 2, 160; W, H = 8192, 512; r = np.random.default_rng(12); im = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(im); lit = Image.new("RGB", (W, H), 0); L = ImageDraw.Draw(lit); m = W / LEN                # m: pixels per meter
    def X(x): return x * m * S
    def Y(y): return (H - y * m) * S
    def poly(p):                                            # everything is drawn three times, so that the right end fits the left one
        for o in (-LEN, 0, LEN): d.polygon([(X(x + o), Y(y)) for x, y in p], fill=255)
    def line(p, w): [d.line([(X(x + o), Y(y)) for x, y in p], fill=255, width=max(1, int(w * m * S))) for o in (-LEN, 0, LEN)]
    def block(a, b, h, y=-1): poly([(a, y), (b, y), (b, h), (a, h)])
    def limb(x, y, a, ln, w, depth):
        x2, y2 = x + math.sin(a) * ln, y + math.cos(a) * ln; line([(x, y), (x2, y2)], w)
        if depth == 0: return
        for k in range(2 + (r.random() < .55)): limb(x2, y2, a + r.uniform(-.62, .62) + .05 * a, ln * r.uniform(.62, .84), w * .62, depth - 1)
    def pine(x, h):
        n = 11; line([(x, 0), (x, h * .5)], .25)
        for i in range(n):
            y0 = h * (.12 + .88 * i / n); hh = h * .20; wl, wr = h * .19 * (1 - i / n) * r.uniform(.72, 1.2, 2); q = [(x - wl, y0 - .16 * hh)]                             # one ring of branches, ragged below
            for t in np.linspace(-.8, .8, 6): q.append((x + (wl if t < 0 else wr) * t, y0 + hh * r.uniform(-.10, .10)))
            poly(q + [(x + wr, y0 - .12 * hh), (x, min(h, y0 + hh))])
    def house(a, b, wall, ridge, chimney): block(a, b, wall); poly([(a - .4, wall - .1), (b + .4, wall - .1), ((a + b) / 2, ridge)]); block(chimney - .3, chimney + .3, ridge + .35, wall)
    block(-1, LEN + 1, 1.1)
    for x in np.arange(0, LEN, .5): h = 1.1 + r.uniform(.2, .8); [d.ellipse([X(x - .6 + o), Y(h), X(x + .6 + o), Y(.2)], fill=255) for o in (-LEN, 0, LEN)]
    for a, b, h in ((4, 17, 4.6), (17, 21, 5.4), (46, 63, 5.0), (63, 66, 6.2), (139, 152, 4.3)): block(a, b, h)
    for x, w, h in ((7.0, 1.4, 5.2), (12.6, .9, 5.0), (50.4, 1.8, 5.6), (57.0, 1.0, 5.5), (148.6, 1.2, 4.9)): block(x, x + w, h)                                       # air units on the flat roofs
    poly([(142.6, 4.2), (147.4, 4.2), (147.4, 5.0), (145, 6.0), (142.6, 5.0)])
    block(30, 40, 5.2, 4.4); block(35.2, 37.9, 3.3); [block(x, x + .3, 4.6) for x in (31.5, 34.8, 38.2)]; block(41.6, 42.1, 6.6); block(40.6, 43.1, 8.3, 6.5)                                   # gas station with its price sign
    for q in ((84.0, 91.0, 3.0, 5.7, 88.9), (94.2, 100.0, 2.9, 5.2, 95.4), (103.4, 111.0, 3.2, 6.0, 109.0)): house(*q)
    for a, b in ((118.3, 119.4), (120.3, 120.6), (121.7, 121.4), (123.7, 122.6)): line([(a, 0), (b, 6.4)], .16)                                                     # water tower
    line([(118.6, 2.2), (123.4, 2.2)], .08); line([(118.9, 4.3), (123.1, 4.3)], .08); d.ellipse([X(118.4), Y(7.2), X(123.6), Y(5.6)], fill=255); block(118.4, 123.6, 8.1, 6.4); poly([(118.2, 8.1), (123.8, 8.1), (121, 9.25)]); line([(121, 9.2), (121, 9.55)], .06)
    block(127.0, 135.6, 7.0, 3.5); [block(x, x + .35, 3.6) for x in (129.0, 133.2)]                                                                                  # billboard
    for x in (2.6, 23.6, 26.4, 44.6, 68.4, 72.0, 75.4, 78.4, 81.6, 92.6, 101.8, 112.9, 115.4, 125.4, 137.4, 153.6, 156.3, 158.6): limb(x, 0, r.uniform(-.06, .06), r.uniform(1.7, 2.5), .26, 6)
    for x, h in ((24.9, 7.2), (28.2, 6.1), (43.9, 7.4), (67.0, 8.2), (70.2, 6.6), (74.0, 7.4), (0.6, 6.8), (77.0, 5.6), (82.8, 7.0), (102.6, 6.2), (114.0, 8.0), (126.0, 6.9), (136.6, 7.6), (138.3, 5.8), (154.9, 8.2), (157.4, 6.4)): pine(x, h)
    P = [12.0, 29.1, 60.2, 92.0, 116.6, 144.4]
    for x in P: block(x, x + .16, 8.6); line([(x - 1.0, 8.14), (x + 1.1, 8.14)], .12)
    for a, b in zip(P, P[1:] + [P[0] + LEN]):
        for dx in (-.9, 0, .95): t = np.linspace(0, 1, 60); line(list(zip(a + (b - a) * t + dx + .08, 8.25 - 1.0 * 4 * t * (1 - t))), .02)
    al = np.array(im.resize((W, H), Image.LANCZOS)) / 255.0
    def win(x, y, w, h, c): L.rectangle([x * m, H - (y + h) * m, (x + w) * m, H - y * m], fill=c)
    warm, cold, dim, red = (255, 196, 120), (205, 225, 255), (120, 84, 46), (200, 60, 30)
    for x in (5.0, 6.6, 8.2, 11.4): win(x, 1.6, 1.1, 1.3, dim if x != 8.2 else warm)
    for x in (47.5, 50.0, 55.0, 57.5): win(x, 3.4, 1.4, .5, cold if x == 50.0 else dim)
    win(30.2, 4.5, 9.6, .22, cold); win(35.6, 1.4, 1.8, 1.5, warm); win(63.4, 5.2, 2.2, .5, red); win(18.0, 1.2, .9, 1.9, warm); win(40.8, 7.3, 2.1, .75, (150, 40, 24)); win(40.8, 6.7, 2.1, .45, cold)
    for x, y, c in ((85.2, 1.4, dim), (87.6, 1.4, warm), (89.4, 1.4, dim), (95.3, 1.4, dim), (98.2, 1.5, dim), (104.6, 1.5, warm), (106.9, 1.5, warm), (109.2, 1.5, dim)): win(x, y, .5, .95, c); win(x + .56, y, .5, .95, c)       # two sashes
    win(107.0, 4.0, .42, .7, dim); win(120.9, 9.42, .2, .16, (255, 40, 24)); win(127.35, 3.85, 7.9, 2.8, (34, 40, 50)); win(127.35, 3.85, 7.9, .75, (120, 56, 22)); win(128.0, 5.55, 4.4, .42, (110, 116, 126)); win(128.0, 4.95, 2.9, .28, (80, 86, 96))
    for x in (139.9, 141.4, 149.0, 150.5): win(x, 1.5, 1.1, 1.5, dim)
    win(143.3, 1.3, 3.4, 1.7, (190, 205, 225)); win(143.4, 4.55, 3.2, .42, red)
    e = np.array(lit.filter(ImageFilter.GaussianBlur(.8))) / 255.0; e = e * (al[..., None] > .4)
    for k, n in enumerate(("arch_treeline", "arch_treeline2")): h = slice(k * W // 2, (k + 1) * W // 2); save(n + "_a", np.dstack([np.full((H, W // 2, 3), .02), al[:, h]])); save(n + "_e", e[:, h])

def paint():
    """Road paint, 2 m tile: chipped, cracked, worn through where wheels pass."""
    N = 1024; a = fbm(N, N, 6, 3, 8, .62); b = fbm(N, N, 40, 8, 5, .6); c = np.abs(fbm(N, N, 5, 21, 7, .5)); crack = sm(.012, .03, c); w = sm(-.24, -.10, a * .75 + b * .5 + .06) * crack; col = .86 + .10 * a + .06 * b; save("arch_paint_a", np.dstack([srgb(np.clip(np.stack([col, col, col * .985], 2) * .74, 0, 1)), w]))
def chain():
    """Chain-link wire, 0.5 m tile with 60 mm diamonds."""
    N = 1024; k = 8; y, x = np.mgrid[0:N, 0:N] / N; u, v = (x + y) * k, (x - y) * k; wig = .012; f = lambda a, b: np.abs(((a + wig * np.sin(b * math.tau)) % 1) - .5) * 2; d1, d2 = f(u, v), f(v, u); w = .13; al = np.maximum(sm(w, w * .6, 1 - d1), sm(w, w * .6, 1 - d2)); over = (np.floor(u) + np.floor(v)) % 2; r1, r2 = np.clip((1 - d1) / w, 0, 1), np.clip((1 - d2) / w, 0, 1); sh = np.where(r1 < r2, 1 - .55 * r1 ** 2, 1 - .55 * r2 ** 2) * (.9 + .1 * over); n = fbm(N, N, 30, 2, 4); c = sh * (.55 + .12 * n); save("arch_chainlink_a", np.dstack([srgb(np.stack([c, c * 1.01, c * 1.02], 2)), al]))
def grating():
    """Steel bar grating, 0.5 m tile: bearing bars every 31 mm along u, twisted rods every 100 mm along v. Bars are drawn wider than they are (they stand upright, 30 mm deep), or the floor would vanish from a few meters away."""
    N = 1024; y, x = np.mgrid[0:N, 0:N] / N; n = fbm(N, N, 24, 5, 5); d = np.abs(((y * 16) % 1) - .5) * 2; w = .36; bar = sm(w, w * .72, d); r = np.abs(((x * 5) % 1) - .5) * 2; tw = .10 + .022 * np.sin(y * 16 * math.tau); rod = sm(tw, tw * .72, r); al = np.maximum(bar, rod)
    c = np.where(bar > .5, .62 + .30 * np.clip(1 - d / w, 0, 1) ** .5, .50 + .22 * np.clip(1 - r / np.maximum(tw, 1e-3), 0, 1)) + .10 * n; rust = np.clip(fbm(N, N, 5, 9, 5) - .22, 0, 1) * 2.2; col = np.stack([c * (1 - .35 * rust) + .10 * rust, c * (1 - .55 * rust) + .03 * rust, c * (1.01 - .72 * rust)], 2); save("arch_grating_a", np.dstack([srgb(np.clip(col * .62, 0, 1)), al]))
def plate():
    """Tear plate, 0.5 m tile: lozenges in turns to the left and to the right, worn bright on top."""
    N = 1024; y, x = np.mgrid[0:N, 0:N] / N; k = 12; h = np.zeros((N, N))
    for o in (0, 1):
        u, v = x * k + .5 * o, y * k + .5 * o; i, j = np.floor(u), np.floor(v); a, b = u - i - .5, v - j - .5; s = np.where((i + j + o) % 2 > 0, 1, -1) * .7071; p, q = (a + b * s / .7071) * .7071, (b - a * s / .7071) * .7071; h = np.maximum(h, sm(1, .55, (p / .31) ** 2 + (q / .10) ** 2))
    n = fbm(N, N, 6, 12, 7, .6); fine = fbm(N, N, 90, 4, 3); wear = np.clip(.5 + 1.1 * n, 0, 1); c = .40 + .16 * n + .05 * fine + .26 * h * wear; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 5.2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 5.2
    nn = np.stack([-gx, gy, np.ones_like(gx)], 2); nn /= np.linalg.norm(nn, axis=2, keepdims=True); save("arch_plate_a", srgb(np.clip(np.stack([c, c * 1.0, c * 1.01], 2), 0, 1))); save("arch_plate_n", nn * .5 + .5)
def grime():
    """Building-scale dirt for walls, 16 m tile (format: formats.h, `macro`): R albedo x2, G roughness shift, B water, A cavity."""
    N = 1024; big = fbm(N, N, 3, 41, 7, .5); st = np.zeros((N, N), np.float32); r = np.random.default_rng(6)
    for _ in range(150):                                    # runs of dirty water below seams and pipes
        x, y, ln, w, s = r.integers(N), r.integers(N), r.integers(60, 420), r.uniform(1.5, 9), r.uniform(.05, .34); t = np.arange(ln) / ln; off = np.cumsum(r.normal(0, .12, ln))
        for i in range(0, ln): xs = np.arange(int(-3 * w), int(3 * w) + 1); st[(y + i) % N, (x + xs + int(off[i])) % N] += s * np.exp(-(xs / w) ** 2) * (1 - t[i]) ** .8 * min(1, i / 6)
    st = np.clip(st, 0, .75); a = .5 * (1 + .16 * big) * (1 - .62 * st); g = .5 + .10 * big + .08 * st; save("arch_grime_m", np.dstack([a, g, np.zeros_like(a), np.ones_like(a)]))

def decals():
    """Stains and marks. Blood, cracks, holes and leaves are cut out (ragged, speckled alpha); the names in BLEND keep a real soft alpha and are drawn with the blended material. Colors are dark, the alpha carries the shape."""
    BLEND = ("stain_", "tires", "scuffs", "footprints", "watermark", "scorch")
    N = 2048; sheet = np.zeros((N, N, 4), np.float32); R = {}; rng = np.random.default_rng(77); white = rng.random((N, N)).astype(np.float32); white = cv2.GaussianBlur(white, (0, 0), .7); white = (white - white.min()) / (white.max() - white.min())
    def put(name, x, y, w, h, m, soft, rgb, hard=False):
        """soft: 0..1 coverage. For cut-out marks it is turned into speckle, dense in the middle and thinning out."""
        if name.startswith(BLEND): sheet[y:y + h, x:x + w, 3] = np.clip(soft * (.78 + .44 * white[y:y + h, x:x + w]), 0, .97); sheet[y:y + h, x:x + w, :3] = np.broadcast_to(rgb, (h, w, 3)); R[name] = [x, y, w, h, *m]; return
        al = soft if hard else (soft > np.clip(white[y:y + h, x:x + w] * .8 + .12, 0, .97)) * 1.0; al = al * (soft > .02); al = al if hard else cv2.GaussianBlur(al.astype(np.float32), (0, 0), .55); sheet[y:y + h, x:x + w, 3] = al; sheet[y:y + h, x:x + w, :3] = rgb if np.ndim(rgb) == 3 else np.broadcast_to(rgb, (h, w, 3)); R[name] = [x, y, w, h, *m]
    def g(w, h): y, x = np.mgrid[0:h, 0:w]; return (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1
    # oil stains and old spills
    for i in range(3): X, Y = g(508, 508); q = fbm(508, 508, 4, 300 + i, 6); r = np.hypot(X, Y) + q * .55; ring = np.exp(-((r - .62) / .05) ** 2) * .5; put(f"stain_{i}", 2 + i * 512, 2, 508, 508, (1.6, 1.6), np.clip(sm(.80, .26, r) * (.58 + .16 * q) + ring * .55, 0, .9), np.array([.018, .015, .012]) if i != 1 else np.array([.05, .032, .018]))
    # tire marks
    X, Y = g(508, 508); q = fbm(508, 508, 6, 330, 6); cv = X - .22 * (Y + .2) ** 2; tr = sum(np.exp(-((cv - o) / .085) ** 4) for o in (-.42, .5)); rib = .75 + .25 * np.sin((cv * 90)); put("tires", 1538, 2, 508, 508, (2.6, 5.2), np.clip(tr * rib * (.62 + .5 * q) * sm(1.0, .75, np.abs(Y)), 0, .9), np.array([.012, .012, .012]))
    # drag marks and a dried blood trail
    X, Y = g(1020, 252); q = fbm(252, 1020, 3, 340, 6, .55, 12); qq = noise(252, 1020, 60, 5, 4); path = .28 * np.sin(X * 2.6 + .4); c = np.exp(-((Y - path) / (.33 + .16 * q)) ** 4) * sm(1.02, .7, np.abs(X)); put("blood_trail", 2, 514, 1020, 252, (4.4, 1.1), np.clip(c * (.60 + .55 * qq + .35 * q), 0, .95), np.array([.040, .0035, .003]))
    X, Y = g(508, 252); q = fbm(252, 508, 4, 350, 6, .5, 8); r = np.hypot(X * .9, Y * 1.05) + q * .45; sp = np.zeros((252, 508), np.float32)
    for _ in range(90): a, rr, s = rng.uniform(0, math.tau), rng.uniform(.3, .95), rng.uniform(.006, .035); sp = np.maximum(sp, sm(1, .7, np.hypot((X - math.cos(a) * rr) * 2.0, Y - math.sin(a) * rr) / (s * 2)))
    put("blood_pool", 1026, 514, 508, 252, (1.5, .75), np.clip(np.maximum(sm(.62, .48, r), sp), 0, 1), np.array([.034, .003, .0025]), True)
    # scuffs and shoe prints
    X, Y = g(508, 252); sc = np.zeros((252, 508), np.float32)
    for _ in range(60): x0, y0, a, ln, w = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.normal(0, .35), rng.uniform(.1, .7), rng.uniform(.004, .02); u = (X - x0) * math.cos(a) + (Y - y0) * math.sin(a) * .5; v = -(X - x0) * math.sin(a) + (Y - y0) * math.cos(a) * .5; sc = np.maximum(sc, np.exp(-(v / w) ** 2) * sm(ln, ln * .5, np.abs(u)) * rng.uniform(.3, .8))
    put("scuffs", 1538, 514, 508, 252, (1.8, .9), cv2.GaussianBlur(sc, (0, 0), 1.1) * .62 * sm(1, .6, np.maximum(np.abs(X), np.abs(Y))), np.array([.02, .019, .018]))
    im = Image.new("L", (1020, 252), 0); d = ImageDraw.Draw(im)
    for i in range(6):
        x = 60 + i * 172; y = 84 if i % 2 else 172; sole = Image.new("L", (170, 80), 0); q = ImageDraw.Draw(sole); q.rounded_rectangle([4, 12, 112, 68], 27, fill=230); q.rounded_rectangle([118, 18, 164, 62], 18, fill=230); [q.line([(k, 0), (k + 10, 80)], fill=0, width=4) for k in range(12, 168, 12)]; sole = sole.rotate(rng.uniform(-9, 9), expand=True); im.paste(sole, (x - 40, y - 44), sole)
    f = np.array(im) / 255.0 * (.62 + .5 * fbm(252, 1020, 6, 360, 5, .5, 24)) * np.linspace(1, .45, 1020)[None]; put("footprints", 2, 770, 1020, 252, (3.4, .84), np.clip(f, 0, .9), np.array([.022, .019, .016]))
    # cracks in the slab
    im = Image.new("L", (1016, 1016), 0); d = ImageDraw.Draw(im)
    def crack(x, y, a, n, w):
        for _ in range(n):
            a += rng.normal(0, .28); x2, y2 = x + math.cos(a) * 26, y + math.sin(a) * 26; d.line([(x, y), (x2, y2)], fill=255, width=max(1, int(w))); x, y = x2, y2; w *= .985
            if rng.random() < .10 and w > 2: crack(x, y, a + rng.choice((-1, 1)) * rng.uniform(.5, 1.1), int(n * .4), w * .6)
    for a in (0.3, 2.4, 4.4): crack(508, 508, a, 34, 5)
    c = np.array(im.resize((508, 508), Image.LANCZOS)) / 255.0; put("cracks", 1026, 770, 508, 508, (2.6, 2.6), c, np.array([.012, .011, .010]), True)
    # bullet strikes in painted block: bright spall with a dark hole
    X, Y = g(508, 508); col = np.zeros((508, 508, 3), np.float32); al = np.zeros((508, 508), np.float32); q = fbm(508, 508, 20, 370, 5)
    for i in range(17):
        cx, cy = (rng.normal(0, .42), rng.normal(0, .30)) if i else (0, 0); s = rng.uniform(.05, .10); r = np.hypot(X - cx, Y - cy) / s + q * .9; a = sm(1.05, .9, r); hole = sm(.42, .30, r); cc = np.array([.42, .40, .36])[None, None] * (1 - hole[..., None]) + np.array([.02, .018, .016]) * hole[..., None]; col = col * (1 - a[..., None]) + cc * a[..., None]; al = np.maximum(al, a)
    put("bullets", 1538, 770, 508, 508, (1.1, 1.1), al, col, True)
    # water marks on ceilings and walls, brown rims
    X, Y = g(508, 508); q = fbm(508, 508, 4, 380, 6); r = np.hypot(X, Y) + q * .5; w = sum(np.exp(-((r - k) / .03) ** 2) * s for k, s in ((.72, .30), (.55, .16), (.36, .10))) + .34 * sm(.78, .60, r) * (.8 + .5 * fbm(508, 508, 7, 381, 5)); put("watermark", 2, 1026, 508, 508, (2.2, 2.2), np.clip(cv2.GaussianBlur(w.astype(np.float32), (0, 0), 2.2), 0, .8), np.array([.10, .066, .034]))
    # soot
    X, Y = g(508, 508); q = fbm(508, 508, 5, 390, 6); r = np.hypot(X, Y * .9 + .1) + q * .35; put("scorch", 514, 1026, 508, 508, (2.4, 2.4), np.clip(sm(.95, .15, r), 0, .97), np.array([.006, .006, .006]))
    # paint runs of a hurried spray message: an arrow and strokes
    im = Image.new("L", (1020, 508), 0); d = ImageDraw.Draw(im); P = lambda pts, w: (d.line(pts, fill=255, width=w, joint="curve"), [d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255) for x, y in pts]); P([(90, 260), (420, 236), (860, 250)], 34); P([(700, 120), (880, 252), (690, 390)], 34)
    for x, ln in ((180, 90), (400, 150), (640, 70), (872, 170), (700, 60)): d.line([(x, 250), (x + 2, 250 + ln)], fill=230, width=7)
    a = np.array(im.filter(ImageFilter.GaussianBlur(5))) / 255.0; mist = np.array(im.filter(ImageFilter.GaussianBlur(26))) / 255.0; put("spray_arrow", 2, 1538, 1020, 508, (2.2, 1.1), np.clip(sm(.35, .6, a) + mist * .55, 0, .98), np.array([.60, .035, .02]))
    X, Y = g(1016, 508); tt = Image.new("L", (1016, 508), 0); d = ImageDraw.Draw(tt); from PIL import ImageFont; f = ImageFont.truetype("/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf", 200); f.set_variation_by_axes([32, 700]); d.text((40, 20), "HOLD", 255, f); d.text((40, 235), "HERE", 255, f); d.line([(600, 440), (980, 110)], fill=255, width=30); d.line([(980, 110), (850, 120)], fill=255, width=30); d.line([(980, 110), (960, 240)], fill=255, width=30)
    a = np.array(tt.filter(ImageFilter.GaussianBlur(7))) / 255.0; mist = np.array(tt.filter(ImageFilter.GaussianBlur(24))) / 255.0; put("spray_hold", 1026, 1538, 1016, 508, (2.4, 1.2), np.clip(sm(.30, .58, a + .06 * fbm(508, 1016, 12, 400, 4)) + mist * .5, 0, .98), np.array([.72, .70, .64]))
    # white salt and water edge, leaves
    lv = Image.new("RGBA", (508, 508), 0); d = ImageDraw.Draw(lv)
    for _ in range(70):
        x, y, a, s = rng.uniform(30, 478), rng.uniform(30, 478), rng.uniform(0, math.tau), rng.uniform(9, 19); c = [(96, 58, 26), (70, 40, 20), (120, 82, 34), (52, 34, 20)][rng.integers(4)]; p = [(x + math.cos(a + t) * s * k, y + math.sin(a + t) * s * k) for t, k in ((0, 1.25), (.5, .55), (1.0, .9), (1.6, .42), (2.4, .7), (3.14, .8), (3.9, .7), (4.7, .42), (5.3, .9), (5.8, .55))]; d.polygon(p, fill=(*c, 255)); d.line([(x, y), (x - math.cos(a) * s * 1.6, y - math.sin(a) * s * 1.6)], fill=(60, 36, 20, 255), width=2)
    q = np.array(lv) / 255.0; put("leaves", 1026, 1282, 508, 252, (1.6, .8), q[128:380, :, 3], (np.where(q <= .04045, q / 12.92, ((q + .055) / 1.055) ** 2.4))[128:380, :, :3], True)
    X, Y = g(508, 252); dd = np.zeros((252, 508), np.float32); [dd.__iadd__(np.exp(-(((X - rng.uniform(-.9, .9)) * 2) ** 2 + (Y - rng.uniform(-.9, .9)) ** 2) / rng.uniform(.0002, .003))) for _ in range(160)]; put("drops", 1538, 1282, 508, 252, (1.2, .6), np.clip(dd, 0, 1), np.array([.016, .015, .014]), True)
    out = sheet.copy(); out[..., :3] = srgb(sheet[..., :3]); save("arch_decals_a", out); json.dump({"_size": N, **{k: [int(q) if i < 4 else q for i, q in enumerate(v)] for k, v in R.items()}}, open(os.path.join(HERE, "decals.json"), "w"), indent=0)

def tape():
    """Caution tape, half a meter long, repeats along U."""
    im = Image.new("RGB", (1024, 128), (226, 168, 18)); d = ImageDraw.Draw(im); f = ImageFont.truetype("/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf", 86); f.set_variation_by_axes([32, 850]); t = "CAUTION"; w = d.textlength(t, f); d.text((300 - w / 2, 64), t, (18, 17, 16), f, anchor="lm")
    for x in range(600, 1024, 106): d.polygon([(x, 128), (x + 53, 128), (x + 106, 0), (x + 53, 0)], (18, 17, 16))
    a = np.asarray(im, float) / 255; n = fbm(128, 1024, 5, 41, wcells=30)[..., None]; save("arch_tape_a", a * (.72 + .5 * n))
def lot():
    """Asphalt at building scale for parking lot, alley and driveway, 20 m tile (format: formats.h, `macro`). Same oil, patches, wheel ruts and puddles as tex/asphalt_wet_m of the shared set, but only a few crack-sealer seams that follow the paving lanes: that one has nine wandering ones, which tangle."""
    sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(HERE, "..", "textures")); import tiles_photo as tp, texlib as T
    n, tile, s = 2048, 20.0, 1300; N = T.noise; step, blur = T.step, T.blur; n1 = N(n, 1.0, 40, 700, s + 1); n2 = N(n, 1.7, 3, 40, s + 2); low = N(n, 1.7, 1, 7, s + 3); x, y = T.grid(n); g = np.random.default_rng(11); P = []
    def seam(p0, p1, amp, w):
        t = np.linspace(0, 1, 420); d = np.subtract(p1, p0); L = math.hypot(*d); k = np.arange(1, 26); o = (np.sin(math.tau * (k[None] * t[:, None] * max(1, round(L)) + g.random(25)[None])) * (amp / k ** 1.05 * g.uniform(.4, 1, 25))[None]).sum(1); o = o if L > .99 else o * np.minimum(1, np.minimum(t, 1 - t) * 14)
        P.append((np.array(p0)[None] + t[:, None] * d[None] + o[:, None] * np.array([-d[1], d[0]])[None] / L, w, 1.0))
    seam((.17, 0), (.17, 1), .011, 4.4); seam((.66, 0), (.66, 1), .013, 4.8)                                                 # along the lanes, through the whole tile
    seam((.17, .30), (.66, .24), .012, 4.0); seam((.66, .70), (1.17, .78), .012, 4.2)                                         # across
    seam((.66, .47), (.86, .60), .010, 3.2); seam((.17, .86), (.36, .72), .010, 3.0); seam((.17, .55), (.02, .47), .008, 3.0)      # ends that nobody followed any further
    snake = T.lines(n, P) * step(-1.5, -.9, N(n, 1.2, 6, 60, s + 31)); snake = step(.35, .6, blur(T.warp(snake, 1.5 * n2, 1.5 * N(n, 1.7, 3, 40, s + 20)), 1.0) + .10 * n1)
    line = T.cracks(n, 9, s + 5, 200, .0036, .42, 1.1, .05) * (1 - snake); d, i, _ = T.cells(n, 5200, s + 6); gator = (1 - step(.0004, .0016, d[..., 1] - d[..., 0])) * step(1.3, 1.9, N(n, 1.7, 2, 12, s + 7) + .15 * n1); crk = np.clip(line + gator * .55, 0, 1); patch = np.zeros((n, n), np.float32); h = np.random.default_rng(s + 8); edge = patch.copy()
    for _ in range(4): w, e = h.uniform(.05, .16, 2); cx, cy = h.random(2); u = np.maximum(np.abs(np.mod(x - cx + .5, 1) - .5) - w / 2, np.abs(np.mod(y - cy + .5, 1) - .5) - e / 2) * tile + .012 * n1; patch = np.maximum(patch, step(.01, -.01, u)); edge = np.maximum(edge, np.exp(-(u / .022) ** 2))
    oil = tp.blobs(n, 26, (.006, .022), s + 9, .55, .5); drip = tp.blobs(n, 170, (.0010, .0035), s + 10, .3, .4, value=(.3, 1)); rut = blur(tp.tracks(n, tile, 7, 1.55, .24, s + 11, (.4, 1), .03, (9, 20)), 6); skid = blur(tp.tracks(n, tile, 4, 1.5, .17, s + 12, (.4, 1), .05, (2, 6)), 1.4) * step(-1, 1, n1); gum = T.specks(n, 160, .8, 1.8, s + 13, soft=.8, value=(.4, 1))
    a = 1 + .10 * low + .05 * n2 + .02 * n1 - .22 * patch - .46 * snake - .40 * oil - .25 * drip - .28 * skid + .10 * rut - .35 * crk + .48 * gum - .25 * edge; rs = -.10 * snake - .22 * oil - .08 * drip - .07 * rut + .05 * patch - .05 * skid + .03 * n2 + .1 * crk
    dip = N(n, 1.8, 1, 24, s + 14) + .07 * N(n, 1.5, 18, 120, s + 15) + .75 * rut + .4 * step(.0, .05, patch) * (1 - patch) - .1 * snake; w = tp.puddles(T.rank(dip)); A = np.clip(1 - .75 * crk - .4 * edge * (1 - snake) - .3 * snake, 0, 1)
    save("arch_lot_m", np.stack([np.clip(a * .5, 0, 1), np.clip(rs + .5, 0, 1), w, A], -1)); print(f"seams cover {100 * float((snake > .5).mean()):.1f} %, albedo x{a.mean():.3f}, rough {rs.mean():+.3f}")
def exit():
    """Face of the exit signs, cut out of the finished sign sheet: only the red letters shine. The whole plate shining turns into a white patch in a blackout, when the eyes are used to the dark."""
    x, y, w, h = json.load(open(os.path.join(HERE, "..", "textures", "sign_atlas.json")))["exit_sign"][:4]; a = np.asarray(Image.open(os.path.join(TEX, "sign_atlas_a.png")).convert("RGB").crop((x, y, x + w, y + h)).resize((w * 2, h * 2), Image.LANCZOS), float) / 255
    red = sm(.25, .60, a[..., 0] - a[..., 1])[..., None]; save("arch_exit_a", a); save("arch_exit_e", srgb(red * np.array([1.0, .016, .007]) + (1 - red) * np.array([.045, .030, .026])))
ALL = dict(lot=lot, exit=exit, tape=tape, sky=sky, treeline=treeline, paint=paint, chain=chain, grating=grating, plate=plate, grime=grime, decals=decals)
if __name__ == "__main__":
    os.makedirs(TEX, exist_ok=True)
    for n in sys.argv[1:] or ALL: ALL[n]()
