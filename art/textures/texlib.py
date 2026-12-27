"""Building blocks for seamless PBR textures. Every function works on a torus: what leaves on one side comes back on the other.
Images are float32 arrays, y grows downward, colors are LINEAR unless a name says srgb. Heights are in meters, so normals have real slopes.
Interpreter: ~/gen3d/.venv/bin/python (numpy, scipy, cv2, PIL, numba)."""
import os, math
import numpy as np, cv2, scipy.fft as sf
from scipy.spatial import cKDTree
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex"); PHOTO = os.path.join(HERE, "photo")
TMP = os.environ.get("BF_TMP") or os.path.join(ROOT, "build", "textures"); os.makedirs(TMP, exist_ok=True)      # same folder as in design.py
W = 6                                                                      # FFT threads

# ---------------------------------------------------------------- color
def lin(s): s = np.asarray(s, np.float32); return np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4).astype(np.float32)
def srgb(l): l = np.clip(np.asarray(l, np.float32), 0, 1); return np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055).astype(np.float32)
def lum(c): return c[..., 0] * .2126 + c[..., 1] * .7152 + c[..., 2] * .0722
def hexlin(h): h = h.lstrip("#"); return lin(np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32))
def photo(name, size=None):
    """A generated photo from art/textures/photo as linear RGB."""
    p = next(os.path.join(PHOTO, name + e) for e in (".png", ".jpg", ".webp") if os.path.exists(os.path.join(PHOTO, name + e)))
    a = lin(np.asarray(Image.open(p).convert("RGB"), np.float32) / 255); return a if size is None or a.shape[0] == size else resize(a, size)

# ---------------------------------------------------------------- small helpers
def sat(x): return np.clip(x, 0, 1)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t):
    t = np.asarray(t, np.float32)
    if np.ndim(t) == 2 and (np.ndim(a) == 3 or np.ndim(b) == 3 or np.shape(a) == (3,) or np.shape(b) == (3,)): t = t[..., None]
    return a * (1 - t) + b * t
def unit(x): lo, hi = float(x.min()), float(x.max()); return (x - lo) / max(hi - lo, 1e-9)
def rank(x):
    """Replaces values by their rank 0..1 (flat histogram), so thresholds cover a known share of the area."""
    o = np.empty(x.size, np.float32); o[np.argsort(x, axis=None, kind="stable")] = np.linspace(0, 1, x.size, dtype=np.float32); return o.reshape(x.shape)
def resize(a, n, m=None):
    """Seamless resize (wraps a border first)."""
    h, w = a.shape[:2]; m = m or n; p = 16; b = np.pad(a, ((p, p), (p, p)) + ((0, 0),) * (a.ndim - 2), mode="wrap"); sy, sx = n / h, m / w
    if n < h: return cv2.resize(a, (m, n), interpolation=cv2.INTER_AREA)
    gx = ((np.arange(m) + .5) / sx - .5 + p).astype(np.float32); gy = ((np.arange(n) + .5) / sy - .5 + p).astype(np.float32); X, Y = np.meshgrid(gx, gy)
    return cv2.remap(b.astype(np.float32), X, Y, cv2.INTER_LANCZOS4)
def roll(a, fx, fy): return np.roll(a, (int(fy * a.shape[0]), int(fx * a.shape[1])), (0, 1))
def grid(n, m=None): m = m or n; y, x = np.meshgrid((np.arange(n) + .5) / n, (np.arange(m) + .5) / m, indexing="ij"); return x.astype(np.float32), y.astype(np.float32)

# ---------------------------------------------------------------- frequency domain
def _freq(h, w): return np.meshgrid(sf.fftfreq(h, 1 / h), sf.rfftfreq(w, 1 / w), indexing="ij")
def blur(a, s, sx=None):
    """Gaussian blur with wrap-around; s in pixels (sy), sx for a different horizontal width."""
    if a.ndim == 3: return np.stack([blur(a[..., i], s, sx) for i in range(a.shape[2])], -1)
    sx = s if sx is None else sx; fy, fx = _freq(*a.shape); g = np.exp(-2 * np.pi ** 2 * ((fy / a.shape[0] * s) ** 2 + (fx / a.shape[1] * sx) ** 2)).astype(np.float32)
    return sf.irfft2(sf.rfft2(a.astype(np.float32), workers=W) * g, s=a.shape, workers=W).astype(np.float32)
def noise(n, beta=1.0, lo=1, hi=None, seed=0, ax=1.0, ay=1.0, m=None):
    """Gaussian noise with a 1/f^beta amplitude spectrum between lo and hi cycles per tile, zero mean, unit deviation. ax, ay > 1 stretch the grain along x or y."""
    m = m or n; g = np.random.default_rng(seed); s = sf.rfft2(g.standard_normal((n, m), np.float32), workers=W); fy, fx = _freq(n, m); f = np.sqrt((fy * ay) ** 2 + (fx * ax) ** 2)
    hi = hi or max(n, m); f0 = np.maximum(f, 1e-6); amp = f0 ** -beta * step(lo * .5, lo, f0) * (1 - step(hi, hi * 1.6, f0)); amp[0, 0] = 0
    r = sf.irfft2(s * amp.astype(np.float32), s=(n, m), workers=W); return (r / max(r.std(), 1e-9)).astype(np.float32)
def warp(a, dx, dy):
    """Moves pixels by dx, dy (pixels) with wrap-around."""
    h, w = a.shape[:2]; p = int(max(np.abs(dx).max(), np.abs(dy).max())) + 3; b = np.pad(a, ((p, p), (p, p)) + ((0, 0),) * (a.ndim - 2), mode="wrap").astype(np.float32)
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); return cv2.remap(b, (X + p + dx).astype(np.float32), (Y + p + dy).astype(np.float32), cv2.INTER_CUBIC)
def delight(img, radius, keep=0.0):
    """Removes slow brightness changes (lighting) from a photo but keeps its color; keep = share of the slow tone variation that stays."""
    l = lum(img); b = blur(l, radius); g = (l.mean() / np.maximum(b, 1e-4)) ** (1 - keep); return img * g[..., None]
def tone(img, mean, contrast=1.0, chroma=1.0):
    """Sets the average color (linear) and scales contrast and color variation around it."""
    mean = np.asarray(mean, np.float32); l = lum(img); m = max(float(l.mean()), 1e-5); k = (np.maximum(l, 1e-5) / m) ** contrast; c = img / np.maximum(l, 1e-5)[..., None]; c = c / c.mean((0, 1)); c = 1 + (c - 1) * chroma
    o = mean * c * k[..., None]; return np.clip(o * (mean / np.maximum(o.mean((0, 1)), 1e-6)), 0, 1).astype(np.float32)

# ---------------------------------------------------------------- cells, lines, specks
def cells(n, count, seed=0, jitter=1.0, k=2, m=None, pts=None, warpn=None):
    """Periodic Voronoi: distances (in tile units) to the k nearest points and the index of the nearest. warpn = (dx, dy) in tile units bends the borders."""
    m = m or n; g = np.random.default_rng(seed)
    if pts is None: pts = g.random((count, 2), np.float32)
    x, y = grid(n, m)
    if warpn is not None: x = np.mod(x + warpn[0], 1); y = np.mod(y + warpn[1], 1)
    d, i = cKDTree(np.mod(pts, 1 - 1e-7), boxsize=1).query(np.stack([np.clip(x, 0, 1 - 1e-6).ravel(), np.clip(y, 0, 1 - 1e-6).ravel()], 1), k=k, workers=W); d = d.reshape(n, m, -1).astype(np.float32); i = i.reshape(n, m, -1); return d, i, pts
def lines(n, paths, m=None, ss=2):
    """Draws anti-aliased wrapped polylines. paths = [(points Nx2 in tile units, width px, value)]; later lines cover earlier ones."""
    m = m or n; big = np.zeros((n * ss, m * ss), np.float32)
    for p, w, v in paths:
        p = np.asarray(p, np.float64); lo = np.floor(p.min(0) - .02).astype(int); hi = np.floor(p.max(0) + .02).astype(int)
        for ox in range(lo[0], hi[0] + 1):
            for oy in range(lo[1], hi[1] + 1):
                q = ((p - (ox, oy)) * (m * ss, n * ss) * 16).round().astype(np.int32); cv2.polylines(big, [q.reshape(-1, 1, 2)], False, float(v), max(1, int(round(w * ss))), cv2.LINE_AA, 4)
    return cv2.resize(big, (m, n), interpolation=cv2.INTER_AREA)
def scratches(n, count, length, width=1.0, seed=0, angle=None, spread=math.pi, curve=.3, value=(.3, 1.0), m=None):
    """Random gently curved scratches. length in tile units (mean), width in px. angle/spread limit the direction."""
    g = np.random.default_rng(seed); P = []
    for _ in range(count):
        a = (angle if angle is not None else 0) + g.uniform(-spread, spread); L = length * g.exponential() + length * .15; k = 14; t = np.linspace(0, 1, k); c = g.normal(0, curve) * 1.2
        ang = a + c * t; st = L / k * np.stack([np.cos(ang), np.sin(ang)], 1); p = g.random(2) + np.cumsum(st, 0); P.append((p, width * g.uniform(.6, 1.5), g.uniform(*value)))
    return lines(n, P, m)
def specks(n, count, rmin, rmax, seed=0, m=None, soft=.8, value=(.4, 1.0)):
    """Random round dots, radius in px."""
    m = m or n; g = np.random.default_rng(seed); o = np.zeros((n, m), np.float32)
    for _ in range(count):
        r = rmin * (rmax / rmin) ** (g.random() ** 1.6); y, x = g.random() * n, g.random() * m; R = int(r + 3); Y, X = np.ogrid[-R:R + 1, -R:R + 1]; iy, ix = int(y), int(x); d = np.sqrt((Y - (y - iy)) ** 2 + (X - (x - ix)) ** 2); v = np.clip((r - d) / soft + .5, 0, 1) * g.uniform(*value)
        yy = np.arange(iy - R, iy + R + 1) % n; xx = np.arange(ix - R, ix + R + 1) % m; o[np.ix_(yy, xx)] = np.maximum(o[np.ix_(yy, xx)], v)
    return o
def cracks(n, count, seed=0, steps=220, stride=.006, wander=.35, width=1.2, branch=.02, m=None):
    """Wandering, branching hairline cracks."""
    g = np.random.default_rng(seed); P = []
    def walk(p, a, s, w, depth):
        q = [p.copy()]
        for i in range(s):
            a += g.normal(0, wander) * .35; p = p + stride * np.array([math.cos(a), math.sin(a)]) * g.uniform(.5, 1.3); q.append(p.copy())
            if depth < 2 and g.random() < branch: walk(p.copy(), a + g.choice([-1, 1]) * g.uniform(.5, 1.2), int(s * g.uniform(.15, .45)), w * .7, depth + 1)
        P.append((np.array(q), w, 1.0))
    for _ in range(count): walk(g.random(2), g.uniform(0, 2 * math.pi), int(steps * g.uniform(.5, 1.3)), width, 0)
    return lines(n, P, m)
def fingerprints(n, count, size, seed=0, m=None):
    """Smudged finger marks: oval ridge patterns; size = finger width in tile units."""
    m = m or n; g = np.random.default_rng(seed); o = np.zeros((n, m), np.float32)
    for _ in range(count):
        c = g.random(2); a = g.uniform(0, math.pi); s = size * g.uniform(.8, 1.2); R = int(s * 1.3 * n); Y, X = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32) / (s * n); x = X * math.cos(a) + Y * math.sin(a); y = -X * math.sin(a) + Y * math.cos(a); d = np.sqrt((x / .5) ** 2 + (y / .72) ** 2)
        whorl = np.sin((np.sqrt((x * 1.2) ** 2 + (y * .8 + .15) ** 2) + .05 * np.sin(6 * x + 3 * y)) * 2 * math.pi * 13); f = (1 - step(.75, 1.0, d)) * (.55 + .45 * whorl) * g.uniform(.35, 1) * (.5 + .5 * step(-1, 1, x * g.uniform(-2, 2) + y * g.uniform(-2, 2)))
        yy = (np.arange(-R, R + 1) + int(c[1] * n)) % n; xx = (np.arange(-R, R + 1) + int(c[0] * m)) % m; o[np.ix_(yy, xx)] = np.maximum(o[np.ix_(yy, xx)], f)
    return o

# ---------------------------------------------------------------- maps
def normal(h, tile_m, tile_m_y=None, amp=1.0):
    """Tangent normal (OpenGL, +Y up) from a height field in meters; amp > 1 stores exaggerated slopes for materials that set normal_scale = 1 / amp."""
    n, m = h.shape; dx = tile_m / m; dy = (tile_m_y or tile_m * n / m) / n; k = np.array([3, 10, 3], np.float32) / 32
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / dx; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / dy
    gx = gx * k[1] + (np.roll(gx, 1, 0) + np.roll(gx, -1, 0)) * k[0]; gy = gy * k[1] + (np.roll(gy, 1, 1) + np.roll(gy, -1, 1)) * k[0]
    v = np.stack([-gx * amp, gy * amp, np.ones_like(h)], -1); return (v / np.linalg.norm(v, axis=-1, keepdims=True)).astype(np.float32)
def occlusion(h, tile_m, radii=(2, 6, 18), strength=1.0):
    """Cheap cavity occlusion: how far a point lies under its surroundings compared with the search radius."""
    px = tile_m / h.shape[1]; o = np.zeros_like(h)
    for r in radii: o += np.clip((blur(h, r) - h) / (r * px), 0, 1)
    return np.exp(-1.6 * strength * o).astype(np.float32)
def add_normals(a, b): v = np.stack([a[..., 0] / a[..., 2] + b[..., 0] / b[..., 2], a[..., 1] / a[..., 2] + b[..., 1] / b[..., 2], np.ones(a.shape[:2], np.float32)], -1); return v / np.linalg.norm(v, axis=-1, keepdims=True)

def _dither(x, seed): g = np.random.default_rng(seed); return x * 255 + g.random(x.shape, np.float32)      # half a step of noise hides 8 bit banding in the dark tones
def write(path, a):
    os.makedirs(os.path.dirname(path), exist_ok=True); t = path[:-4] + ".tmp.png"; Image.fromarray(a).save(t, compress_level=4); os.replace(t, path)
def save(name, albedo=None, nrm=None, ao=None, rough=None, metal=None, alpha=None, emissive=None):
    p = os.path.join(TEX, name); g = lambda x, s: np.clip(np.floor(_dither(x, s)), 0, 255).astype(np.uint8)
    if albedo is not None:
        a = np.clip(albedo, .003, .92); s = g(srgb(a), 1)
        if alpha is not None: s = np.dstack([s, np.clip(alpha * 255 + .5, 0, 255).astype(np.uint8)])
        write(p + "_a.png", s)
    if nrm is not None: write(p + "_n.png", np.clip((nrm * .5 + .5) * 255 + .5, 0, 255).astype(np.uint8))
    if rough is not None:
        o = np.ones_like(rough) if ao is None else ao; k = np.zeros_like(rough) if metal is None else np.broadcast_to(np.asarray(metal, np.float32), rough.shape); write(p + "_orm.png", np.dstack([g(sat(o), 2), g(np.clip(rough, .03, 1), 3), np.clip(k * 255 + .5, 0, 255).astype(np.uint8)]))
    if emissive is not None: write(p + "_e.png", g(srgb(emissive), 4))
    if albedo is not None: l = lum(np.clip(albedo, 0, 1)); print(f"[tex] {name}: {albedo.shape[1]}x{albedo.shape[0]} albedo {np.round(albedo.mean((0, 1)), 3).tolist()} (p1 {np.percentile(l, 1):.3f}, p99 {np.percentile(l, 99):.3f})" + (f" rough {rough.mean():.2f} ({np.percentile(rough, 2):.2f}..{np.percentile(rough, 98):.2f})" if rough is not None else ""), flush=True)
def noseam(a):
    """Seam check: brightest jump across the wrap edge compared with typical neighbor jumps (about 1 = seamless)."""
    a = a.astype(np.float32); a = a if a.ndim == 2 else a.mean(-1); e = (np.abs(a[0] - a[-1]).mean() + np.abs(a[:, 0] - a[:, -1]).mean()) / 2; i = (np.abs(np.diff(a, axis=0)).mean() + np.abs(np.diff(a, axis=1)).mean()) / 2; return e / max(i, 1e-6)
