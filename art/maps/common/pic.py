"""Drawing for the small maps: shapes in meters on a picture in pixels, in the colors of the store's small map (art/map/minimap.py), shrunk in linear light at the end. Needs PIL (~/gen3d/.venv)."""
import math, os
import numpy as np
from PIL import Image, ImageDraw
hexc = lambda h, a=1.0: (h >> 16 & 255, h >> 8 & 255, h & 255, int(a * 255 + .5))
YARD, HALL, BACK, WALK, PATH = hexc(0x283034), hexc(0x343D40), hexc(0x2A3134), hexc(0x46545A), hexc(0x596A70)
LOW, MID, TALL, BOX = (hexc(0x566164), hexc(0x8C9799)), (hexc(0x6B7779), hexc(0xA9B3B4)), (hexc(0x7C888A), hexc(0xB9C2C2)), (hexc(0x3B464B), hexc(0x74828A))          # what stands around by height: fill, outline
WALL, GLASS, RAIL, ORANGE, TREAD, STAIR, WARM = hexc(0xD3D9D8), hexc(0x9CC4CB), hexc(0xC3CDCC), hexc(0xE8894A), (244, 247, 245), (32, 40, 44), hexc(0x8A6A4C)
class Pic:
    def __init__(s, size, world, over=3): s.size, s.w, s.k = size, world, size * over / (world[2] - world[0]); s.im = Image.new("RGBA", (size * over, size * over), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def p(s, x, z): return ((x - s.w[0]) * s.k, (z - s.w[1]) * s.k)
    def poly(s, P, col): s.d.polygon([s.p(*q) for q in P], fill=col)
    def line(s, x0, z0, x1, z1, w, col):
        """A straight bar with square ends that reach half its width further, so that corners close."""
        L = math.hypot(x1 - x0, z1 - z0) or 1; u, v = (x1 - x0) / L * w / 2, (z1 - z0) / L * w / 2; s.poly([(x0 - u - v, z0 - v + u), (x0 - u + v, z0 - v - u), (x1 + u + v, z1 + v - u), (x1 + u - v, z1 + v + u)], col)
    def turned(s, x, z, w, d, a, col, r=0.0, grow=0.0):
        """Rectangle with round corners; a in degrees as in the game."""
        c, n = math.cos(math.radians(a)), math.sin(math.radians(a)); hx, hz = w / 2 + grow, d / 2 + grow; r = min(r + max(grow, 0), hx, hz) if r else 0; q = []
        for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for t in ([a0 + 22.5 * i for i in range(5)] if r > .01 else [a0 + 45]): k = math.radians(t); u, v = (sx * (hx - r) + r * math.cos(k), sz * (hz - r) + r * math.sin(k)) if r > .01 else (sx * hx, sz * hz); q.append((x + u * c + v * n, z + v * c - u * n))
        s.poly(q, col)
    def disc(s, x, z, r, col): x, z = s.p(x, z); r *= s.k; s.d.ellipse([x - r, z - r, x + r, z + r], fill=col)
    def stairs(s, x, z, dx, dz, w, length):
        """Broad treads, a little darker towards the foot."""
        n = 6; gap = .34; t = (length - gap * n) / n; box = lambda a, b, h: [(x + dx * a - dz * h, z + dz * a + dx * h), (x + dx * b - dz * h, z + dz * b + dx * h), (x + dx * b + dz * h, z + dz * b - dx * h), (x + dx * a + dz * h, z + dz * a - dx * h)]
        s.poly(box(0, length + .1, w / 2 + .14), STAIR + (255,))
        for i in range(n): a = gap + i * (t + gap); s.poly(box(a, a + t, w / 2 - .04), tuple(int(STAIR[j] + (TREAD[j] - STAIR[j]) * (1 - .075 * i)) for j in range(3)) + (255,))
    def save(s, path, edge):
        """Shrinks in linear light, weighted by coverage; empty parts carry the color of an edge, so that smaller copies get no dark rim."""
        a = np.asarray(s.im, np.float32) / 255; n = a.shape[0] // s.size; f = lambda q: q.reshape(s.size, n, s.size, n, q.shape[2]).mean((1, 3)); rgb, al = f(a[..., :3] ** 2.2 * a[..., 3:]), f(a[..., 3:])
        rgb = np.where(al > 1e-4, rgb / np.maximum(al, 1e-4), 0) ** (1 / 2.2); rgb[al[..., 0] < 1e-4] = np.array(edge[:3]) / 255; os.makedirs(os.path.dirname(path), exist_ok=True); Image.fromarray((np.dstack([rgb, al]).clip(0, 1) * 255 + .5).astype(np.uint8)).save(path); print(path, s.size)
