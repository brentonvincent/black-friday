"""Painted sprites: light (spark, glow, streak, tracer, ring, electric), water, chips and splinters, shells, bullet holes, blood, scorch, cracks.
Smoke, dust, fire and muzzle flashes are simulated in gas.py. Every function returns frames [n, h, w, 8] (see lib.py)."""
import numpy as np, cv2
from lib import *

# ---------------------------------------------------------------- light
def glow():
    X, Y = grid(128); r = np.hypot(X, Y); g = .55 * np.exp(-(r / .13) ** 2) + .30 * np.exp(-r / .17) + .15 * np.exp(-r / .42); g = np.clip(g - .012, 0, None) * smooth(1, .55, r); g /= g.max(); return finish(pack(1, g))
def spark():
    """A grain that burns, drawn along its path: white core a third as wide as the picture (so that it is still a pixel wide far away), head on the right, faint glow around it."""
    X, Y = grid(64, 16); v = Y / .25; along = smooth(-1, .72, X) ** 1.6 * smooth(1, .84, X); wide = lerp(.10, .38, smooth(-1, .75, X)); a = along * (np.exp(-(v / wide) ** 2) + .05 * np.exp(-np.abs(v) / .30) * smooth(1, .5, np.abs(v))); return finish(pack(1, np.clip(a, 0, 1)))
def streak():
    X, Y = grid(256, 32); v = Y / .125; ends = smooth(-1, -.35, X) * smooth(1, .35, X); wide = lerp(.10, .30, ends); a = ends * (np.exp(-(v / wide) ** 2) + .15 * np.exp(-np.abs(v) / .28) * smooth(1, .5, np.abs(v))); return finish(pack(1, np.clip(a, 0, 1)))
def tracer():
    """Head at the right end: white-hot, then a long tail that thins out."""
    X, Y = grid(256, 32); v = Y / .125; tail = smooth(-1, .9, X) ** 1.7; head = np.exp(-((X - .86) / .06) ** 2 - (v / .55) ** 2) * .6; wide = lerp(.05, .24, smooth(-1, .85, X)); body = tail * smooth(1, .93, X) * (np.exp(-(v / wide) ** 2) + .14 * np.exp(-np.abs(v) / .3) * smooth(1, .5, np.abs(v))); return finish(pack(1, np.clip(body + head * smooth(1, .9, X), 0, 1)))
def ring():
    X, Y = grid(128); r = np.hypot(X, Y); ang = np.arctan2(Y, X); n = polar_noise(ang, r, 26, 3, 5); R = .80 + .02 * (n - .5); edge = np.exp(-((r - R) / .028) ** 2); inner = np.where(r < R, np.exp(-(R - r) / .16), np.exp(-(r - R) / .02)) * .45; a = np.clip((edge + inner) * (.55 + .7 * n), 0, 1) * smooth(1, .92, r); nx, ny = X / (r + 1e-4) * edge, Y / (r + 1e-4) * edge; return finish(pack(1, a, nx, ny, thin=1))
def star():
    """Six thin rays around a point: the glint of a spark or a shard."""
    X, Y = grid(64); a = np.exp(-(np.hypot(X, Y) / .10) ** 2)
    for k, l in ((0, .85), (np.pi / 2, .75), (np.pi / 4, .35), (-np.pi / 4, .35)):
        u, v = X * np.cos(k) + Y * np.sin(k), -X * np.sin(k) + Y * np.cos(k); a = a + .9 * np.exp(-(v / (.018 + .02 * np.clip(1 - np.abs(u) / l, 0, 1))) ** 2) * np.clip(1 - np.abs(u) / l, 0, 1) ** 2
    return finish(pack(1, np.clip(a, 0, 1)))
def electric():
    """Sparks that jump: 0 and 1 a single crooked arc from side to side, 2 and 3 an uneven fork from one point. Thin and white, a blue shine around it."""
    out = []
    for f in range(4):
        rng = np.random.default_rng(70 + f); S = 128 * SS; core = np.zeros((S, S), np.float32)
        def bolt(a, b, rough, w, bright, depth):
            pts = [np.array(a, float), np.array(b, float)]
            for _ in range(6): pts = sum(([p, (p + q) / 2 + np.array([-(q - p)[1], (q - p)[0]]) * rng.normal(0, rough)] for p, q in zip(pts[:-1], pts[1:])), []) + [pts[-1]]
            n = len(pts) - 1
            for i in range(n): cv2.line(core, *(tuple(np.round(q * 16).astype(int)) for q in (pts[i], pts[i + 1])), float(bright * (1 - .55 * i / n)), max(1, int(round(w * SS * (1 - .5 * i / n)))), cv2.LINE_AA, 4)
            if depth:
                for _ in range(depth + 1): i = rng.integers(n // 6, n * 4 // 5); d = pts[min(n, i + 6)] - pts[i]; d /= np.linalg.norm(d) + 1e-6; t = rng.choice([-1, 1]) * rng.uniform(.5, 1.1); d = np.array([d[0] * np.cos(t) - d[1] * np.sin(t), d[0] * np.sin(t) + d[1] * np.cos(t)]); l = rng.uniform(.10, .22) * S; bolt(pts[i], pts[i] + d * l, .16, w * .55, bright * .6, depth - 1)
        if f < 2: bolt((S * .10, S * rng.uniform(.4, .6)), (S * .90, S * rng.uniform(.35, .65)), .15, 1.1, 1., 2)
        else:
            t = rng.uniform(0, 2 * np.pi)
            for k in range(3): t += rng.uniform(1.1, 2.6); l = rng.uniform(.14, .42) * S; bolt((S / 2, S / 2), (S / 2 + np.cos(t) * l, S / 2 + np.sin(t) * l), .18, 1.0, .95, 1)
        wide = 1.1 * cv2.GaussianBlur(core, (0, 0), 1.8 * SS) + 1.1 * cv2.GaussianBlur(core, (0, 0), 6 * SS); a = np.clip(core + wide, 0, 1); col = np.stack([np.clip(core * 1.2 + wide * .30, 0, 1), np.clip(core * 1.2 + wide * .58, 0, 1), np.clip(core * 1.2 + wide, 0, 1)], -1) * a[..., None]; out.append(pack(col, a, premultiplied=True))
    return edge_fade(finish(out), 6)

# ---------------------------------------------------------------- water
def water_drop():
    """A drop with its trail of motion, left to right. Dark middle, bright rim: water shows what is behind it upside down."""
    X, Y = grid(64, 32); v = Y / .5; u = (X - .12) / .82; wide = .50 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) * lerp(.25, 1, smooth(-.9, .45, u)); d = np.abs(v) / (wide + 1e-3); inside = smooth(1.05, .90, d) * (wide > .004); rim = smooth(.45, .98, d) * inside; hi = np.exp(-(((X - .40) / .17) ** 2 + ((v - .20) / .11) ** 2)); a = np.clip(inside * .16 + rim * .40 + hi * .9, 0, 1) * smooth(-.98, -.6, X); ny = np.clip(v / (wide + 1e-3), -1, 1) * inside * .8; nx = np.clip(u, -1, 1) * inside * .6; return finish(pack((.86, .92, 1.), a, nx, ny, thin=1))
def splash():
    """A raindrop hits a wet road, seen a little from above: for a blink a thin low crown, then its edge flies apart into drops that sail outward and fall. 16 pictures, about a sixth of a second; the picture is as wide as the drops fly, some 10 cm."""
    rng = np.random.default_rng(9); S = 64 * SS; frames = []; N = 46; q = rng.uniform(0, 2 * np.pi, N); out = rng.uniform(.30, .92, N); up = rng.uniform(1.1, 2.5, N) * (1.25 - .5 * out); size = rng.uniform(.35, 1.0, N) ** 1.5 * 1.15 + .25; M = 26000; ang = rng.uniform(0, 2 * np.pi, M); high = rng.random(M)
    place = lambda x, y, z: ((x + 1) / 2 * S, (.80 - y * .5 + z * .17) * S); finger = lambda a: .55 + .45 * (.5 + .5 * np.cos(a * 9 + 1.5 * np.sin(a * 2)))
    for f in range(16):
        t = (f + .7) / 16; drops, film = np.zeros((S, S), np.float32), np.zeros((S, S), np.float32)
        for j in range(8):
            u = max(t - .05 * j / 7, 0); x, y = .10 * np.cos(q) + np.cos(q) * out * u, up * u - 2.5 * u * u; ok = y > 0; px, py = place(x, y, (.10 + out * u) * np.sin(q)); px, py = px.astype(int), py.astype(int); ok &= (px >= 0) & (px < S) & (py >= 0) & (py < S); np.add.at(drops, (py[ok], px[ok]), size[ok] / 8)
        r0, r1, H = .10 + .22 * t, .12 + .75 * t, .55 * np.sin(np.clip(t / .42, 0, 1) * np.pi) * (t < .42)
        if H > .02: r = lerp(r0, r1, high ** 1.3); px, py = place(np.cos(ang) * r, high * H * finger(ang), np.sin(ang) * r); np.add.at(film, (np.clip(py.astype(int), 0, S - 1), np.clip(px.astype(int), 0, S - 1)), .25 + 1.2 * (high > .94)); film = cv2.GaussianBlur(film, (0, 0), .40 * SS) / M * S * S * .05 * (1 - smooth(.22, .42, t))
        X, Y = grid(64); foot = np.exp(-((np.hypot(X, (Y + .60) / .34) - (.10 + .55 * t)) / .035) ** 2) * (1 - smooth(.3, 1., t)) * .22
        d = cv2.GaussianBlur(drops, (0, 0), .62 * SS) * 42 + film; a = np.clip(1 - (1 - foot) * np.exp(-d), 0, 1) * (1 - smooth(.80, 1.02, t)); nx, ny = normal_of(cv2.GaussianBlur(np.minimum(d, 1.4), (0, 0), .8 * SS), 8 * SS); frames.append(pack((.92, .96, 1.), a, nx, ny, thin=1))
    return edge_fade(finish(frames), 2)
def spray():
    """A bullet or a foot hits water: some thousand drops shoot up in a narrow jet, slow down in the air, hang for a moment and fall. Ten pictures, half a second; the picture is 0.9 m high, the ground lies at its lower edge."""
    rng = np.random.default_rng(23); S = 128 * SS; N = 5200; frames = []; K, G = 5.2, 9.8; T = np.array([.018, .045, .08, .12, .165, .215, .27, .33, .40, .48])
    jet = rng.random(N) < .60; F = 11; f = rng.integers(0, F, N); aim, top = rng.normal(0, .17, F), rng.uniform(2.6, 7.0, F); top[np.argmin(np.abs(aim))] = 7.0                      # the jet is a bundle of fingers, each as high as it likes
    v = np.where(jet, top[f] * rng.random(N) ** .7, 3.3 * rng.random(N) ** .6); lean = np.where(jet, aim[f] + rng.normal(0, .045, N), rng.uniform(-1.05, 1.05, N)); vx, vy = v * np.sin(lean), v * np.cos(lean)
    born = np.where(jet, rng.random(N) ** 2 * .050, rng.random(N) * .02); size = np.where(rng.random(N) < .06, rng.uniform(1.6, 2.6, N), rng.uniform(.5, 1.2, N)); x0 = rng.normal(0, .010, N)
    def where(t): q = np.clip(t - born, 0, None); e = 1 - np.exp(-K * q); return x0 + vx / K * e, (vy + G / K) / K * e - G / K * q, q > 0
    for n, t in enumerate(T):
        fine, big = np.zeros((S, S), np.float32), np.zeros((S, S), np.float32)
        for j in range(12):                                  # the way every drop flies while the shutter is open
            x, y, there = where(t - .016 * j / 11); ok = there & (y > 0); px, py = ((x / .9 + .5) * S).astype(int), ((.985 - y / .9) * S).astype(int); ok &= (px >= 0) & (px < S) & (py >= 0) & (py < S)
            for pic, sel in ((fine, ok & (size < 1.4)), (big, ok & (size >= 1.4))): np.add.at(pic, (py[sel], px[sel]), size[sel] ** 2 / 12)
        d = cv2.GaussianBlur(fine, (0, 0), .42 * SS) * 11 + cv2.GaussianBlur(big, (0, 0), .75 * SS) * 24; mist = cv2.GaussianBlur(fine, (0, 0), 3.2 * SS) * 20 * np.exp(-t / .16)
        a = np.clip(1 - np.exp(-d * .85 - mist), 0, 1) * (1 - .55 * smooth(.30, .50, t)); nx, ny = normal_of(cv2.GaussianBlur(np.minimum(d * .3 + mist, 1.5), (0, 0), 1.6 * SS), 7 * SS); frames.append(pack((.92, .96, 1.), a, nx, ny, thin=1))
    return edge_fade(finish(frames), 2)
def ripple():
    X, Y = grid(128); r = np.hypot(X, Y); w = np.sin((r - .80) * 34) * np.exp(-((r - .78) / .15) ** 2); w += .45 * np.sin((r - .42) * 40) * np.exp(-((r - .42) / .10) ** 2); d = np.cos((r - .80) * 34) * np.exp(-((r - .78) / .15) ** 2) + .45 * np.cos((r - .42) * 40) * np.exp(-((r - .42) / .10) ** 2); a = np.clip(np.abs(w) * .55, 0, 1) * smooth(1, .93, r); k = np.clip(d, -1, 1); return finish(pack((.9, .95, 1.), a * np.clip(.55 + .45 * w, 0, 1), X / (r + 1e-4) * k * .8, Y / (r + 1e-4) * k * .8, thin=1))

# ---------------------------------------------------------------- solid bits: every frame another piece
def shard_poly(rng, n, long=1., wide=1., rough=.25):
    a = np.sort((np.arange(n) + rng.uniform(-.36, .36, n)) / n * 2 * np.pi); r = 1 - rng.uniform(0, rough, n); t = rng.uniform(0, 2 * np.pi) * 0; return np.stack([np.cos(a) * r * long, np.sin(a) * r * wide], -1) @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
def to_px(p, S): return (np.asarray(p) * np.array([1, -1]) + 1) / 2 * S
def chip():
    """Broken concrete: angular lumps with a few flat faces."""
    out = []
    for f in range(4):
        rng = np.random.default_rng(40 + f); S = 64 * SS; X, Y = grid(64); m = poly_mask((S, S), to_px(shard_poly(rng, 7, .82, rng.uniform(.55, .80), .30), S)); h = np.full((S, S), 9., np.float32)
        for _ in range(9): t = rng.uniform(0, 2 * np.pi); h = np.minimum(h, rng.uniform(.45, .85) - (X * np.cos(t) + Y * np.sin(t)) * rng.uniform(.5, 1.3))
        h = h + .07 * fbm((S, S), 22 * SS / 4, 60 + f); nx, ny = normal_of(cv2.GaussianBlur(h, (0, 0), 1.2 * SS / 2), S * .36); g = .62 + .16 * (fbm((S, S), 14 * SS / 4, 70 + f) - .5) + .10 * (noise((S, S), 2.2 * SS / 2, 80 + f) - .5); out.append(pack(np.stack([g, g * .97, g * .92], -1), m, nx, ny, thin=0))
    return finish(out)
def wood_bit():
    """Splinters: long, thin, torn along the grain, two or three fibres that still hold together."""
    out = []
    for f in range(4):
        rng = np.random.default_rng(140 + f); W, H = 64 * SS, 32 * SS; m = np.zeros((H, W), np.float32); X, Y = grid(64, 32)
        for k in range(2 + f % 2):
            n = 11; a0 = rng.uniform(-.95, -.55) if k else -.94; a1 = rng.uniform(.5, .95) if k else .94; xs = np.linspace(a0, a1, n); prof = np.clip(np.minimum((np.arange(n) + .15) / 2.6, (n - 1 - np.arange(n) + .15) / 1.6), 0, 1) ** .8; half = (.115 if k == 0 else .060) * prof * rng.uniform(.6, 1., n); mid = (0 if k == 0 else rng.choice([-1, 1]) * .10) + xs * rng.uniform(-.09, .09) + np.cumsum(rng.normal(0, .010, n)); top = np.stack([xs, mid + half], -1); bot = np.stack([xs + rng.uniform(-.02, .02, n), mid - half], -1)[::-1]; p = np.concatenate([top, bot]); m = np.maximum(m, poly_mask((H, W), np.stack([(p[:, 0] + 1) / 2 * W, H / 2 - p[:, 1] * W / 2], -1)))
        g = cv2.resize(noise((H, 30), 2.4, 150 + f), (W, H), interpolation=cv2.INTER_CUBIC); g2 = cv2.resize(noise((H, 60), 1.3, 160 + f), (W, H), interpolation=cv2.INTER_CUBIC); s = np.clip(.50 + .6 * (g - .5) + .5 * (g2 - .5), 0, 1); c = lerp(hexc('#7a5430'), hexc('#e6c796'), s[..., None]); nx, ny = normal_of(cv2.GaussianBlur(m, (0, 0), 1.2 * SS) + .3 * s, 9 * SS); out.append(pack(c, m, nx, ny, thin=.15))
    return finish(out)
def paper_bit():
    """Torn paper and packaging, a little bent. White, so that the particle's color decides; the torn edge shows lighter fibres."""
    out = []
    for f in range(4):
        rng = np.random.default_rng(240 + f); S = 64 * SS; X, Y = grid(64); m0 = poly_mask((S, S), to_px(shard_poly(rng, rng.integers(4, 7), .84, rng.uniform(.45, .84), .32), S), 1.0 * SS); tear = fbm((S, S), 7 * SS / 2, 250 + f, 4); m = smooth(.44, .56, m0 + (tear - .5) * .60); inner = smooth(.80, .97, cv2.GaussianBlur(m, (0, 0), 1.1 * SS) + (tear - .5) * .25); bend = np.sin(X * rng.uniform(1.6, 3.0) + Y * rng.uniform(-1.9, 1.9) + rng.uniform(0, 6)); crease = np.abs(X * np.cos(1.1 * f) + Y * np.sin(1.1 * f) - rng.uniform(-.2, .2)); nx, ny = normal_of(bend * .24 + .05 * np.exp(-crease / .05) + .015 * tear, S * .5); fold = .80 + .20 * bend - .16 * np.exp(-crease / .03); ink = np.ones((S, S), np.float32)
        if f in (1, 3):
            for k in range(3): y0 = -.4 + .34 * k + rng.uniform(-.05, .05); ink *= 1 - .5 * smooth(.05, .035, np.abs(Y - y0 - .15 * X)) * smooth(.62, .60, np.abs(X + rng.uniform(-.1, .1)))
        g = lerp(.95, .84 * ink * fold, inner); out.append(pack(np.stack([g, g, g], -1), m, nx, ny, thin=.8))
    return finish(out)
def glass_bit():
    """A shard: nearly clear, the broken edges catch the light, some more than others."""
    out = []
    for f in range(4):
        rng = np.random.default_rng(340 + f); S = 64 * SS; p = shard_poly(rng, rng.integers(4, 6), .92, rng.uniform(.42, .80), .55); q = to_px(p, S); m = poly_mask((S, S), q); rim = np.zeros((S, S), np.float32)
        for i in range(len(q)):
            e = np.zeros((S, S), np.uint8); a, b = q[i], q[(i + 1) % len(q)]; cv2.line(e, *(tuple(np.round(v * 16).astype(int)) for v in (a, b)), 255, max(2, int(rng.uniform(1.4, 3.2) * SS)), cv2.LINE_AA, 4); rim = np.maximum(rim, e.astype(np.float32) / 255 * rng.choice([.25, .5, 1.], p=[.35, .3, .35]))
        rim *= m; X, Y = grid(64); t = rng.uniform(0, 3.1); u = X * np.cos(t) + Y * np.sin(t); band = (np.exp(-((u - .12) / .16) ** 2) * .7 + np.exp(-((u + .22) / .05) ** 2)) * m; a = np.clip(.13 * m + .85 * rim + .30 * band, 0, 1); c = lerp(np.array([.42, .62, .56], np.float32), np.array([.95, 1., .99], np.float32), np.clip(rim + .8 * band, 0, 1)[..., None]); nx, ny = normal_of(cv2.GaussianBlur(m, (0, 0), 2.2 * SS), 6 * SS); out.append(pack(c, a, nx * .6 + .35 * np.cos(t), ny * .6 + .35 * np.sin(t), thin=1))
    return finish(out)
def feather():
    """A down feather out of a pillow: curved quill, fine barbs that lean forward and part here and there, fluff at the root."""
    out = []
    for f in range(2):
        rng = np.random.default_rng(440 + f); W, H = 64 * SS, 32 * SS; img = np.zeros((H, W), np.float32); bend = lambda x: .10 * (x * x - .35) * (1 if f == 0 else -1); px = lambda x, y: (int(round((x + 1) / 2 * W * 16)), int(round((H / 2 - y * W / 2) * 16)))
        for side in (-1, 1):
            lean = .55
            for x in np.arange(-.80, .86, .0105):
                u = (x + .80) / 1.66; l = .40 * np.sin(np.pi * np.clip(u * .93 + .05, 0, 1)) ** .6 * rng.uniform(.80, 1.); fluff = np.clip(1 - u / .30, 0, 1); lean += rng.normal(0, .025); lean = np.clip(lean, .35, .8); prev = (x, bend(x)); 
                for j in range(1, 7): k = j / 6; q = (x + lean * l * k * 1.1 - fluff * .12 * np.sin(5 * k + x * 40), bend(x) + side * l * k * (1 - .25 * k) + fluff * rng.normal(0, .012)); cv2.line(img, px(*prev), px(*q), float(.62 - .30 * k), max(1, SS // 2), cv2.LINE_AA, 4); prev = q
        xs = np.linspace(-.97, .84, 40); quill = np.zeros((H, W), np.float32)
        for i in range(39): cv2.line(quill, px(xs[i], bend(xs[i])), px(xs[i + 1], bend(xs[i + 1])), 1., max(1, int(1.6 * SS * (1 - .7 * i / 39))), cv2.LINE_AA, 4)
        a = np.clip(cv2.GaussianBlur(img, (0, 0), .5 * SS) * 1.15 + quill, 0, 1); X, Y = grid(64, 32); g = .86 + .10 * quill; out.append(pack(np.stack([g, g * .985, g * .955], -1), a * .92, 0 * X, np.clip(Y * 2, -1, 1), thin=.9))
    return edge_fade(finish(out), 1)
def shell(length, radius, neck, colors):
    """A casing that turns end over end: 8 pictures of half a turn, drawn as a lit cylinder."""
    out = []; brass, rim_c, inside = colors
    for f in range(8):
        X, Y = grid(32); t = f / 8 * np.pi; c, s = np.cos(t), np.sin(t); u, v = X * c + Y * s, -X * s + Y * c; tilt = .35 + .5 * abs(np.sin(t * 1. + .6)); L, R = length * (1 - .25 * tilt), radius; w = np.where((neck > 0) & (u > L * .45), lerp(R, R * neck, smooth(L * .45, L * .62, u)), R); body = smooth(L, L - .03, np.abs(u)) * smooth(w, w - .04, np.abs(v)); k = np.clip(v / (w + 1e-3), -1, 1); shade = .22 + .55 * np.clip(1 - (k - .25) ** 2 * 1.6, 0, 1) + 1.1 * np.exp(-((k - .38) / .13) ** 2) + .30 * np.exp(-((k + .72) / .12) ** 2); mouth = smooth(1.02, .92, np.hypot((u - L) / (R * tilt * .8 + 1e-3), v / (w + 1e-3))); mouth_in = smooth(.82, .70, np.hypot((u - L) / (R * tilt * .8 + 1e-3), v / (w + 1e-3))); base = smooth(-L + .12, -L + .09, u) * body
        col = brass * shade[..., None]; col = lerp(col, rim_c * (shade * .9)[..., None], base[..., None]); a = np.clip(np.maximum(body, mouth), 0, 1); col = lerp(col, brass * .8, (mouth * (1 - mouth_in))[..., None]); col = lerp(col, np.broadcast_to(inside, col.shape), mouth_in[..., None]); out.append(pack(np.clip(col, 0, 1), a, -s * k * .8, c * k * .8, thin=0))
    return finish(out)
BRASS = (hexc('#c79a3e'), hexc('#a87f30'), hexc('#150f08'))
def shell_9mm(): return shell(.55, .30, 0, BRASS)
def shell_rifle(): return shell(.86, .22, .62, BRASS)
def shell_12g(): return shell(.86, .27, 0, (hexc('#b3261c'), hexc('#c79a3e'), hexc('#1a0a08')))

# ---------------------------------------------------------------- bullet holes: color with alpha, normals from a height map. Four of each
def holes(paint, size=128, looks=4):
    out = []
    for f in range(looks): X, Y = grid(size); r = np.hypot(X, Y); a = np.arctan2(Y, X); out.append(paint(X, Y, r, a, np.random.default_rng(500 + f), 900 + 37 * f))
    return edge_fade(finish(out), 3)
def bullet_concrete():
    def paint(X, Y, r, a, rng, sd):
        sh = X.shape; n = polar_noise(a, r, 7, 1.2, sd, 4); fine = fbm(sh, 10 * SS, sd + 1); rim = .36 + .34 * (n - .35) + .13 * (fine - .5); crater = smooth(rim + .015, rim - .02, r); pit = smooth(.20, .10, r + .08 * (fine - .5)); depth = -crater * (.35 + .65 * smooth(rim, 0, r)) - .8 * pit; grit = fbm(sh, 5 * SS, sd + 2, 4); h = depth * 34 * SS / 4 + crater * (grit - .5) * 9 * SS / 4
        cr = polar_noise(a, r * .4, 9, 1, sd + 3, 3); lines = smooth(.90, .97, ridged(sh, 30 * SS, sd + 4, 3)) * smooth(.78, .30, r) * (cr > .52); h -= lines * 3 * SS / 2; dust = smooth(.82, .25, r + .28 * (n - .5)) * (.20 + .28 * fine)
        g = lerp(.50, .92, grit) * lerp(.55, 1., smooth(.12, rim, r)); col = np.stack([g, g * .965, g * .91], -1); col = lerp(col, np.array([.035, .034, .033], np.float32), (pit * .92)[..., None]); col = lerp(col, np.array([.05, .05, .05], np.float32), (lines * (1 - crater) * .8)[..., None]); shade = 1 - .62 * crater * smooth(rim - .09, rim - .01, r) * smooth(-.15, .15, Y); col = col * shade[..., None]; al = np.clip(np.maximum(crater, np.maximum(dust, lines * .7)), 0, 1); nx, ny = normal_of(cv2.GaussianBlur(h, (0, 0), .5 * SS), 1.); return pack(col, al, nx * crater, ny * crater, thin=0)
    return holes(paint)
def bullet_metal():
    def paint(X, Y, r, a, rng, sd):
        sh = X.shape; n = polar_noise(a, r, 9, 1.4, sd, 4); hole = smooth(.150, .125, r * (1 + .30 * (n - .5))); lip = np.exp(-((r - .185) / .035) ** 2); dent = smooth(.46, .12, r); bare_r = .34 + .22 * (polar_noise(a, r, 5, 1., sd + 5, 4) - .4); bare = smooth(bare_r + .02, bare_r - .02, r); h = (-dent * 16 + lip * 11 - hole * 26) * SS / 2; brushed = polar_noise(a, r * .2, 60, 1, sd + 6, 3); g = .42 + .35 * brushed + .35 * lip; col = np.stack([g, g * .99, g * .97], -1); burn = smooth(.40, .16, r) * (1 - bare * .55) * .7; col = lerp(col, np.array([.015, .014, .014], np.float32), hole[..., None]); soot = smooth(.62, .18, r + .2 * (n - .5)) * .35; col = np.where((bare < .5)[..., None], np.array([.05, .048, .045], np.float32), col); al = np.clip(np.maximum(np.maximum(bare, hole), np.maximum(soot, burn * .5)), 0, 1); nx, ny = normal_of(h, 1.); return pack(col, al, nx * smooth(.6, .4, r), ny * smooth(.6, .4, r), thin=0)
    return holes(paint)
def bullet_wood():
    def paint(X, Y, r, a, rng, sd):
        sh = X.shape; grain = cv2.resize(noise((sh[0], 24), 2.6 * SS, sd), (sh[1], sh[0]), interpolation=cv2.INTER_CUBIC); fib = cv2.resize(noise((sh[0], 60), 1.3 * SS, sd + 1), (sh[1], sh[0]), interpolation=cv2.INTER_CUBIC); q = np.hypot(X * .52, Y * 1.55); tear = .30 + .34 * (grain - .45) + .16 * (fib - .5); open_ = smooth(tear + .03, tear - .03, q); hole = smooth(.135, .10, r * (1 + .25 * (fib - .5))); h = (-open_ * (6 + 10 * fib) - hole * 26) * SS / 2; c = lerp(hexc('#a87a4a'), hexc('#ecd2a4'), np.clip(.35 + .7 * fib + .3 * (grain - .5), 0, 1)[..., None]); c = lerp(c, np.array([.02, .014, .010], np.float32), hole[..., None]); halo = smooth(.34, .12, r) * .5; al = np.clip(np.maximum(np.maximum(open_, hole), halo * .6), 0, 1); c = np.where((open_ + hole < .4)[..., None], np.array([.05, .035, .022], np.float32), c); nx, ny = normal_of(cv2.GaussianBlur(h, (0, 0), .5 * SS), 1.); return pack(c, al, nx, ny, thin=0)
    return holes(paint)
def bullet_cardboard():
    def paint(X, Y, r, a, rng, sd):
        sh = X.shape; n = polar_noise(a, r, 6, 1.1, sd, 4); fine = fbm(sh, 7 * SS, sd + 1); rim = .185 + .16 * (n - .35); hole = smooth(rim + .015, rim - .015, r); torn_r = rim + .10 + .20 * (polar_noise(a, r, 8, 1, sd + 3, 4) - .35); torn = smooth(torn_r + .015, torn_r - .015, r) * (1 - hole); flute = .5 + .5 * np.sin(X * 62); c = lerp(hexc('#a07848'), hexc('#d8b888'), np.clip(.3 + .5 * fine + .3 * flute, 0, 1)[..., None]); lip = np.exp(-((r - rim - .03) / .035) ** 2); h = (lip * 9 - hole * 22 + torn * fine * 5) * SS / 2; c = lerp(c, np.array([.016, .011, .007], np.float32), hole[..., None]); crease = smooth(.86, .95, ridged(sh, 26 * SS, sd + 5, 2)) * smooth(.75, .3, r) * .35; al = np.clip(np.maximum(np.maximum(hole, torn), crease), 0, 1); c = np.where((hole + torn < .3)[..., None], np.array([.10, .065, .035], np.float32), c); nx, ny = normal_of(cv2.GaussianBlur(h, (0, 0), .4 * SS), 1.); return pack(c, al, nx, ny, thin=0)
    return holes(paint, looks=2)
def bullet_plastic():
    def paint(X, Y, r, a, rng, sd):
        sh = X.shape; n = polar_noise(a, r, 5, 1., sd, 3); hole = smooth(.16, .135, r * (1 + .16 * (n - .5))); lip = np.exp(-((r - .205) / .045) ** 2); stress = smooth(.50, .18, r + .28 * (n - .5)) * (.30 + .25 * polar_noise(a, r * .3, 40, 1, sd + 1, 3)); h = (lip * 13 - hole * 26) * SS / 2; c = np.stack([.75 + 0 * r] * 3, -1); c = lerp(c, np.array([.86, .86, .84], np.float32), lip[..., None]); c = lerp(c, np.array([.012, .012, .013], np.float32), hole[..., None]); al = np.clip(np.maximum(np.maximum(hole, lip * .55), stress), 0, 1); nx, ny = normal_of(h, 1.); return pack(c, al, nx * smooth(.5, .3, r), ny * smooth(.5, .3, r), thin=.2)
    return holes(paint, looks=2)
def cracks(X, Y, r, a, rng, sd, rays, reach, rings):
    """Lines that run out from the middle, fork, and are joined by a few rings: broken glass or concrete."""
    S = X.shape[0]; img = np.zeros((S, S), np.float32); c = S / 2; tips = []
    for k in range(rays):
        t = (k + rng.uniform(-.32, .32)) / rays * 2 * np.pi; p = np.array([c, c]) + np.array([np.cos(t), np.sin(t)]) * S * .03; l = rng.uniform(.55, 1.) * reach * S / 2; pts = [p.copy()]; w = 1.
        for _ in range(14): t += rng.normal(0, .10); p = p + np.array([np.cos(t), np.sin(t)]) * l / 14; pts.append(p.copy())
        for i in range(14): cv2.line(img, *(tuple(np.round(q * 16).astype(int)) for q in (pts[i], pts[i + 1])), float(1 - .72 * i / 14), max(1, int(round((2.0 - 1.4 * i / 14) * SS / 2))), cv2.LINE_AA, 4)
        tips.append(pts)
        if rng.random() < .55:
            i = rng.integers(3, 9); q = pts[i].copy(); tt = t + rng.choice([-1, 1]) * rng.uniform(.35, .8)
            for j in range(7): q2 = q + np.array([np.cos(tt), np.sin(tt)]) * l / 16; cv2.line(img, *(tuple(np.round(v * 16).astype(int)) for v in (q, q2)), float(.6 - .06 * j), max(1, SS // 3), cv2.LINE_AA, 4); q = q2; tt += rng.normal(0, .12)
    for k in range(rings):
        for i in range(rays):
            if rng.random() < .28: continue
            u = (k + 1) / (rings + 1) * rng.uniform(.85, 1.15) * 10 * .75; A, B = tips[i], tips[(i + 1) % rays]; j0, j1 = int(np.clip(u, 0, 13)), int(np.clip(u * rng.uniform(.85, 1.15), 0, 13)); cv2.line(img, *(tuple(np.round(v * 16).astype(int)) for v in (A[j0], B[j1])), float(.75 - .4 * k / rings), max(1, SS // 3), cv2.LINE_AA, 4)
    return np.clip(img, 0, 1)
def bullet_glass():
    def paint(X, Y, r, a, rng, sd):
        n = polar_noise(a, r, 8, 1.2, sd, 4); hole = smooth(.085, .065, r * (1 + .4 * (n - .5))); frost = smooth(.24, .10, r + .12 * (n - .5)); ln = cracks(X, Y, r, a, rng, sd, rng.integers(9, 13), .92, 4); g = .85 + .15 * n; c = np.stack([g * .96, g, g * .99], -1); c = lerp(c, np.array([.02, .025, .025], np.float32), hole[..., None]); al = np.clip(np.maximum(np.maximum(hole * .9, frost * (.55 + .35 * n)), ln * .85), 0, 1); nx, ny = normal_of(cv2.GaussianBlur(ln, (0, 0), .8 * SS) * 6 * SS, 1.); return pack(c, al, nx, ny, thin=1)
    return holes(paint)
def crack():
    X, Y = grid(256); r = np.hypot(X, Y); a = np.arctan2(Y, X); rng = np.random.default_rng(77); ln = cracks(X, Y, r, a, rng, 1, 11, .95, 2); wide = cv2.GaussianBlur(ln, (0, 0), 1.6 * SS); n = fbm(X.shape, 18 * SS, 71); mid = smooth(.26, .05, r + .18 * (n - .5)); g = lerp(.10, .62, mid * n); c = np.stack([g, g * .97, g * .92], -1); al = np.clip(np.maximum(ln * .92, np.maximum(wide * .35, mid * .75)), 0, 1); nx, ny = normal_of(-cv2.GaussianBlur(ln, (0, 0), .7 * SS) * 7 * SS - mid * 6 * SS * (.4 + n), 1.); return edge_fade(finish(pack(c, al, nx, ny, thin=0)), 4)
def scorch():
    """What a grenade leaves on concrete: a shallow broken crater, dense soot that runs out in rays, and little pits where the splinters hit."""
    X, Y = grid(384); sh = X.shape; r = np.hypot(X, Y); a = np.arctan2(Y, X); rng = np.random.default_rng(35); fine = fbm(sh, 9 * SS, 34); n = fbm(sh, 46 * SS, 33); big = polar_noise(a, r * .1, 7, 1., 32, 3)
    ray = np.clip((polar_noise(a, r * .10, 58, 1., 31, 3) - .36) / .34, 0, 1); reach = .27 + (.10 + .62 * ray ** 1.5) * (.45 + .9 * big); soot = smooth(reach * 1.12, reach * .22, r) * (.86 + .5 * (fine - .5)); cloud = smooth(.46, .10, r + .30 * (n - .5)); thin = smooth(.92, .25, r + .35 * (n - .5)) * .22
    k = 150; t = rng.uniform(0, 2 * np.pi, k); d = .14 + rng.gamma(2.2, .15, k); d = np.minimum(d, .9); px = np.stack([np.cos(t) * d, -np.sin(t) * d], 1) * sh[0] / 2 + sh[0] / 2; sz = rng.uniform(.7, 2.4, k) * SS * (1.2 - .6 * d); pits = np.clip(blot(sh, px, sz), 0, 1); chipped = np.clip(blot(sh, px + 1.0 * SS, sz * 1.5), 0, 1) * (1 - pits)
    rim = .092 + .075 * (polar_noise(a, r, 8, 1.4, 36, 4) - .4); crater = smooth(rim + .012, rim - .012, r); grit = fbm(sh, 5 * SS, 37, 4); h = -crater * (.4 + .6 * smooth(rim, 0, r)) * 26 * SS / 2 + crater * (grit - .5) * 16 * SS / 2 - pits * 5 * SS
    al = np.clip(1 - (1 - soot * .90) * (1 - cloud * .80) * (1 - thin), 0, .96) * smooth(1, .88, r); g = .010 + .016 * fine + .10 * chipped * (1 - soot); c = np.stack([g, g * .93, g * .86], -1); cg = lerp(.10, .42, grit) * lerp(.35, 1., smooth(0, rim * .8, r)); c = lerp(c, np.stack([cg, cg * .96, cg * .90], -1), (crater * .85)[..., None]); al = np.maximum(al, np.maximum(crater * .97, np.maximum(pits * .9, chipped * .45) * smooth(1, .9, r)))
    nx, ny = normal_of(cv2.GaussianBlur(h, (0, 0), .5 * SS), 1.); k = np.maximum(crater, pits); return edge_fade(finish(pack(c, al, nx * k, ny * k, thin=0)), 4)

# ---------------------------------------------------------------- blood: dark, thick in the middle, thin at the edge
def splat(seed, w, drops, spread, one_way):
    S = w * SS; rng = np.random.default_rng(seed); pts, sz = [], []; X, Y = grid(w)
    for _ in range(26): t = rng.uniform(0, 2 * np.pi); d = abs(rng.normal(0, .13)); pts.append((S / 2 + np.cos(t) * d * S / 2 + (-.45 * S / 2 if one_way else 0), S / 2 + np.sin(t) * d * S / 2)); sz.append(rng.uniform(.045, .11) * S / 2)
    for _ in range(drops):
        if one_way: t = rng.normal(0, .30); d = rng.gamma(2.4, .24); cx = -.45
        else: t = rng.uniform(0, 2 * np.pi); d = .16 + rng.gamma(2., spread); cx = 0.
        s = rng.gamma(1.6, .011) * (1.3 - .5 * min(d, 1.6)) + .004; n = int(3 + 9 * min(1, d)) if one_way or rng.random() < .5 else 1
        for i in range(n): q = d - i * s * .8; pts.append((S / 2 + (cx + np.cos(t) * q) * S / 2, S / 2 + np.sin(t) * q * S / 2)); sz.append(max(.0035, s * (1 - .82 * i / max(1, n))) * S / 2)
    f = blot((S, S), pts, sz, 1., 2.) + .18 * (fbm((S, S), 16 * SS, seed + 3) - .5); m = smooth(.42, .54, f); thick = np.clip(f - .42, 0, 1.4) / 1.4; h = cv2.GaussianBlur(np.minimum(f, 1.), (0, 0), 1.2 * SS); nx, ny = normal_of(h, 9 * SS); c = lerp(np.array([.20, .008, .006], np.float32), np.array([.045, .002, .002], np.float32), np.clip(thick * 1.6, 0, 1)[..., None]); return edge_fade(finish(pack(c, m * lerp(.72, .97, np.clip(thick * 2.4, 0, 1)), nx * m, ny * m, thin=.1)), 4)
def blood_splat_a(): return splat(5, 256, 90, .16, False)
def blood_splat_b(): return splat(8, 256, 130, .2, True)
def blood_drop():
    out = []
    for f in range(2):
        X, Y = grid(32); rng = np.random.default_rng(600 + f); t = np.arctan2(Y, X); R = .55 + .22 * (polar_noise(t, np.hypot(X, Y), 4, 1, 610 + f, 2) - .5); r = np.hypot(X * (1.0 if f else .75), Y * (1.35 if f else 1.)); m = smooth(R + .06, R - .06, r); k = np.clip(r / R, 0, 1); hi = np.exp(-(((X + .16) / .13) ** 2 + ((Y - .20) / .10) ** 2)); c = lerp(np.array([.16, .006, .005], np.float32), np.array([.05, .002, .002], np.float32), k[..., None]) + hi[..., None] * .35; out.append(pack(c, m, X / (r + .2) * k, Y / (r + .2) * k, thin=.4))
    return finish(out)
