"""Helpers for the effect sprites. A sprite is a numpy array [frames, height, width, 8], float:
   0..2 color, linear light, already multiplied by alpha | 3 alpha | 4,5 normal x (right), y (up), -1..1 | 6 glow (fire inside the smoke) | 7 thin (1 = light from behind shines through)
Everything is painted SS times larger and then averaged down, so edges are clean. x runs to the right, y runs DOWN in the arrays (like the picture)."""
import numpy as np, cv2
SS = 4

def grid(w, h=None, ss=SS):
    """Pixel centers, x and y from -1 to 1 along the longer side (y up)."""
    h = h or w; W, H = w * ss, h * ss; m = max(W, H); x = (np.arange(W) + .5 - W / 2) / (m / 2); y = -(np.arange(H) + .5 - H / 2) / (m / 2)
    return np.meshgrid(x.astype(np.float32), y.astype(np.float32))
def down(a, ss=SS):
    h, w = a.shape[:2]; return a.reshape(h // ss, ss, w // ss, ss, *a.shape[2:]).mean((1, 3))
def smooth(a, b, x): t = np.clip((x - a) / (b - a + 1e-9), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def noise(shape, cell, seed):
    """Soft random values 0..1 with bumps about `cell` pixels wide."""
    h, w = shape; r = np.random.default_rng(seed); gh, gw = int(np.ceil(h / cell)) + 4, int(np.ceil(w / cell)) + 4; g = r.random((gh, gw)).astype(np.float32); ox, oy = r.random(2)
    X, Y = np.meshgrid((np.arange(w, dtype=np.float32) / cell + 1 + ox).astype(np.float32), (np.arange(h, dtype=np.float32) / cell + 1 + oy).astype(np.float32)); return cv2.remap(g, X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
def fbm(shape, cell, seed, octaves=5, gain=.5):
    s = np.zeros(shape, np.float32); a, t = 1., 0.
    for o in range(octaves):
        if cell / 2 ** o < 1.5: break
        s += a * noise(shape, cell / 2 ** o, seed * 101 + o); t += a; a *= gain
    return s / t
def ridged(shape, cell, seed, octaves=5): 
    s = np.zeros(shape, np.float32); a, t = 1., 0.
    for o in range(octaves):
        if cell / 2 ** o < 1.5: break
        s += a * (1 - np.abs(noise(shape, cell / 2 ** o, seed * 77 + o) * 2 - 1)); t += a; a *= .5
    return s / t
def polar_noise(ang, rad, k_ang, k_rad, seed, octaves=4):
    """Noise in rays around the middle: k_ang bumps around the circle, k_rad along the radius. No seam."""
    s = np.zeros(ang.shape, np.float32); a, t = 1., 0.; r = np.random.default_rng(seed)
    for o in range(octaves):
        n = max(3, int(k_ang * 2 ** o)); m = max(2, int(k_rad * 2 ** o)) + 3; g = r.random((m, n)).astype(np.float32); g = np.concatenate([g, g[:, :4]], 1); u = (ang / (2 * np.pi) % 1.) * n; v = np.clip(rad, 0, 1.6) * k_rad * 2 ** o
        s += a * cv2.remap(g, np.clip(u, 0, n + 1).astype(np.float32), np.clip(v, 0, m - 1).astype(np.float32), cv2.INTER_LINEAR); t += a; a *= .5
    return s / t
def normal_of(height, scale):
    """Normal of a height map (height in pixels of the big picture)."""
    gy, gx = np.gradient(height * scale); n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n[..., 0], n[..., 1]
def pack(color, alpha, nx=None, ny=None, glow=None, thin=None, premultiplied=False):
    h, w = alpha.shape; o = np.zeros((h, w, 8), np.float32); c = np.broadcast_to(np.asarray(color, np.float32), (h, w, 3)); o[..., :3] = c if premultiplied else c * alpha[..., None]; o[..., 3] = alpha
    o[..., 4] = 0 if nx is None else nx; o[..., 5] = 0 if ny is None else ny; o[..., 6] = 0 if glow is None else glow; o[..., 7] = .5 if thin is None else thin; return o
def over(top, under):
    """Puts one picture on top of another."""
    a = top[..., 3:4]; o = under.copy(); o[..., :4] = top[..., :4] + under[..., :4] * (1 - a); o[..., 4:] = top[..., 4:] * a + under[..., 4:] * (1 - a); return o
def finish(pics, ss=SS):
    """Big pictures -> frames. Normals and the other numbers are averaged by how visible they are, and carried on outside the shape so that small sizes stay right."""
    out = []
    for p in (pics if isinstance(pics, list) else [pics]):
        w = p[..., 3:4] + 1e-4; q = p.copy(); q[..., 4:] *= w; d = down(q, ss); d[..., 4:] /= down(w, ss); out.append(d)
    return np.stack(out)
def edge_fade(f, px=3):
    """The outermost pixels are empty, so that neighbours in the atlas never show."""
    n, h, w, c = f.shape; x = np.minimum(np.arange(w), np.arange(w)[::-1]); y = np.minimum(np.arange(h), np.arange(h)[::-1]); k = np.clip((np.minimum(x[None], y[:, None]) - .5) / px, 0, 1).astype(np.float32); f = f.copy(); f[..., :4] *= k[None, ..., None]; return f
def blot(shape, points, sizes, amount=1., power=2.):
    """Adds up soft round blobs (used for drops and splatter). points in pixels."""
    h, w = shape; f = np.zeros(shape, np.float32)
    for (x, y), s in zip(points, sizes):
        r = int(s * 3) + 2; x0, x1, y0, y1 = max(0, int(x) - r), min(w, int(x) + r + 1), max(0, int(y) - r), min(h, int(y) + r + 1)
        if x0 >= x1 or y0 >= y1: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5 - x, np.arange(y0, y1) + .5 - y); f[y0:y1, x0:x1] += amount * np.exp(-((X * X + Y * Y) / (s * s)) ** (power / 2))
    return f
def srgb(v): v = np.clip(v, 0, 1); return np.where(v <= .0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - .055)
def linear(v): v = np.asarray(v, np.float32); return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def hexc(h): h = h.lstrip('#'); return linear(np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32))
def fire_color(t):
    """What the renderer makes of the glow channel (Sprite::heat = 1)."""
    t = np.clip(t, 0, None); return np.stack([t, .62 * t ** 2.2, .30 * t ** 4], -1)
def poly_mask(shape, pts, blur=0):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.round(np.asarray(pts) * 16).astype(np.int32)], 255, lineType=cv2.LINE_AA, shift=4); m = m.astype(np.float32) / 255; return cv2.GaussianBlur(m, (0, 0), blur) if blur else m
