"""Seamless materials that start from a generated photo (art/textures/photo): floors, asphalt, rust, woods, cardboard, leather, carpet, plus soil, paper and the building-scale maps.
  ~/gen3d/.venv/bin/python art/textures/tiles_photo.py [names...]      (no names = all)
The photo gives color and small shapes; its lighting is taken out, height and roughness are derived, wear is added on top. Tile sizes are the ones in materials.py.
Where the photos come from (gen_batch.py, <job>_<seed>.png, stored as jpg):
  jobs/refine.json   concrete_a = concrete_polished_2k_211 (starts from concrete_polished_a_12, kept as photo/init_concrete_polished.png)
  jobs/tiles.json    concrete_a2 = concrete_polished_a_13, concrete_b = concrete_polished_b_22, concrete_r = concrete_rough_32, concrete_r2 = concrete_rough_31, asphalt = asphalt_44, asphalt2 = asphalt_42,
                     rust = rust_52, rust2 = rust_53, pallet = wood_pallet_62, laminate = wood_laminate_71 (turned by 90 degrees), dark = wood_dark_83, cardboard = cardboard_92, leather = leather_101, carpet = carpet_122
Soil and paper are made without a photo."""
import sys, math, time
import numpy as np
from scipy import ndimage as ndi
from texlib import *
from tiles_made import C, solid
REG = {}
def mat(f): REG[f.__name__] = f; return f
def hp(l, s): return l / np.maximum(blur(l, s), 1e-4)                      # small detail without lighting, 1 = average
def band(l, a, b): return blur(l, a) - blur(l, b)
def twice(a, k=2): return np.tile(a, (k, k, 1) if a.ndim == 3 else (k, k))
def arcs(n, count, r, sweep, width, seed, value=(.2, 1), layers=3, m=None):
    """Curved machine marks (power trowel, buffer, mop): parts of circles. r and width in tile units / px. Layers add up."""
    g = np.random.default_rng(seed); o = 0
    for _ in range(layers):
        P = []
        for _i in range(count // layers):
            c = g.random(2); R = g.uniform(*r); a = g.uniform(0, 2 * math.pi); s = g.uniform(*sweep) * g.choice([-1, 1]); t = a + np.linspace(0, s, 40); e = g.uniform(.8, 1.2); P.append((np.stack([c[0] + R * np.cos(t), c[1] + R * e * np.sin(t)], 1), g.uniform(*width), g.uniform(*value)))
        o = o + lines(n, P, m, 1)
    return o / layers
def blobs(n, count, r, seed, rough=.35, soft=.12, m=None, value=(.3, 1), ring=.0):
    """Spills and stains: warped discs with uneven outline; ring > 0 leaves a stronger dried edge. r in tile units."""
    m = m or n; g = np.random.default_rng(seed); o = np.zeros((n, m), np.float32); q = noise(n, 1.9, 3, 60, seed + 1, m=m); f = noise(n, 1.4, 14, 160, seed + 2, m=m)
    for _ in range(count):
        c = g.random(2); R = g.uniform(*r); k = int(R * 1.9 * n) + 4; yy = np.arange(int(c[1] * n) - k, int(c[1] * n) + k + 1); xx = np.arange(int(c[0] * m) - k, int(c[0] * m) + k + 1); Y, X = np.meshgrid((yy / n - c[1]) / R, (xx / m - c[0]) / R, indexing="ij"); a = g.uniform(0, math.pi); e = g.uniform(1, 1.9); u, v = X * math.cos(a) + Y * math.sin(a), (Y * math.cos(a) - X * math.sin(a)) * e; ix = np.ix_(yy % n, xx % m)
        d = np.sqrt(u * u + v * v) + rough * .5 * q[ix] + rough * .12 * f[ix]; b = step(1, 1 - soft, d); b = b * (1 - ring) + ring * np.exp(-((d - (1 - soft)) / (soft * .5)) ** 2); o[ix] = np.maximum(o[ix], b * g.uniform(*value))
    return o

# ---------------------------------------------------------------- the store floor
@mat
def concrete_polished(n=2048, tile=4.0):
    """Ground and sealed concrete slab, 4 m: soft clouds, sand grains, trowel arcs, hair cracks, scuffs, dull and glossy patches. Relief is stored 6 times too strong (normal_scale 1/6), it only has to wobble the reflections."""
    s = 1000; a = delight(photo("concrete_a", n), n * .11, .30); b = photo("concrete_b"); fine = hp(lum(twice(b)), 12); fine2 = hp(lum(np.rot90(twice(photo("concrete_a2")))), 20); l0 = lum(a); cloud = rank(blur(l0, 6) + .06 * noise(n, 1.6, 2, 30, s) * l0.std()); f = noise(n, 0, 300, 1000, s + 1); sand = noise(n, -.15, 160, 700, s + 2)
    a = tone(a, (.300, .284, .262), .85, .8) * (np.clip(fine, .45, 1.6) ** .75 * np.clip(fine2, .6, 1.5) ** .5)[..., None]; dark = step(2.7, 3.5, sand); lite = step(2.7, 3.6, -sand); a = mix(a, C(.105, .10, .095), dark * .50); a = mix(a, C(.50, .485, .455), lite * .40)
    swirl = blur(arcs(n, 420, (.06, .17), (.5, 2.2), (1, 7), s + 3), .8); fan = blur(arcs(n, 60, (.10, .16), (.8, 2.4), (18, 60), s + 4), 7); hair = scratches(n, 520, .05, .8, s + 5, None, math.pi, .35, (.15, .8)); long = scratches(n, 40, .16, 1.0, s + 6, None, math.pi, .2, (.3, 1))
    craze = cracks(n, 7, s + 7, 260, .0045, .42, 1.0, .05); craze = blur(craze, .5) * step(-.6, .9, noise(n, 1.2, 4, 60, s + 8)); brk = step(-.5, .8, noise(n, .5, 40, 500, s + 9, ax=1)); scuff = blur(scratches(n, 34, .022, 7, s + 10, None, math.pi, .9, (.25, 1)), .9) * brk; heel = blur(scratches(n, 26, .010, 13, s + 11, None, math.pi, .6, (.2, .8)), 1.4) * brk
    film = rank(noise(n, 1.9, 2, 40, s + 12) + .22 * noise(n, 1.0, 10, 200, s + 18)); wipe = blur(arcs(n, 26, (.12, .30), (.5, 1.6), (30, 90), s + 13), 10); drip = specks(n, 420, 1.2, 11, s + 14, soft=1.6, value=(.15, .8)); drip *= step(.35, .9, unit(noise(n, 1.5, 2, 9, s + 15))); stain = blobs(n, 9, (.02, .055), s + 16, .5, .16, ring=.45); pit = step(3.0, 3.7, noise(n, -.1, 120, 480, s + 17))
    a = a * (1 - .045 * swirl - .05 * (film - .5) - .14 * stain - .16 * drip)[..., None]; a = mix(a, C(.060, .056, .052), np.clip(scuff * .42 + heel * .34, 0, .6)); a = a * (1 - .34 * craze - .55 * pit)[..., None]; a = mix(a, C(.46, .445, .42), hair * .10 + long * .16)
    r = .200 + .12 * (.5 - cloud) + .12 * step(.45, 1.0, film) - .05 * step(.35, .0, film) + .11 * swirl + .10 * fan - .06 * wipe + .012 * noise(n, .8, 20, 300, s + 19) + .16 * scuff + .12 * heel + .10 * drip + .09 * stain + .09 * hair + .10 * long + .10 * dark + .22 * craze + .3 * pit + .010 * f + .05 * (1 - np.clip(fine, .5, 1.2)); r = np.clip(r, .12, .60)
    h = 9e-5 * noise(n, 1.7, 3, 40, s + 20) + 1.5e-5 * noise(n, .9, 30, 220, s + 21) + 2.2e-6 * f + 3.0e-5 * (np.clip(fine, .4, 1.3) - 1) - 1.6e-4 * pit - 7e-5 * craze - 1.4e-5 * long - 1.0e-5 * dark
    save("concrete_polished", a, normal(h, tile, amp=6), np.clip(1 - .30 * craze - .5 * pit, .4, 1), r, 0.0)

def soles(n, tile, walks, seed):
    """Shoe prints along walking lines: 0..1 where a dusty sole touched. Works on a torus of n pixels / tile meters."""
    g = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); px = n / tile; R = int(.20 * px); Y, X = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32) / px; dust = .55 + .45 * step(-.9, .8, noise(n, .8, 30, 700, seed + 1))
    for _ in range(walks):
        p = g.random(2) * tile; a = g.uniform(0, 2 * math.pi); size = g.uniform(.92, 1.1); strength = g.uniform(.45, 1); steps = int(g.uniform(10, 34)); tread = g.integers(0, 3); turn = g.normal(0, .035)
        for i in range(steps):
            a += turn + g.normal(0, .05); p = p + g.uniform(.66, .78) * np.array([math.cos(a), math.sin(a)]); side = 1 if i % 2 else -1; q = p + side * .085 * np.array([-math.sin(a), math.cos(a)]) + g.normal(0, .012, 2); b = a + side * .10 + g.normal(0, .05); u = (X * math.cos(b) + Y * math.sin(b)) / size; v = (-X * math.sin(b) + Y * math.cos(b)) / size * side
            wdt = .046 + .012 * np.exp(-((u - .075) / .07) ** 2) - .012 * np.exp(-((u + .03) / .045) ** 2); bend = .010 * np.cos(u * 11); body = step(1.0, .86, np.abs(v + bend) / wdt) * step(.152, .144, np.abs(u)) * (1 - step(.0, .008, (np.abs(u) - .118)) * step(.55, 1.0, np.abs(v + bend) / wdt + (np.abs(u) - .118) * 14))
            heel = u < -.065; gap = np.abs(u + .062) < .006; pat = (.5 + .5 * np.sign(np.sin(u * 2 * math.pi / .013))) if tread == 0 else (.5 + .5 * np.sign(np.sin((u + np.abs(v) * .9) * 2 * math.pi / .016))) if tread == 1 else (.35 + .65 * ((np.sin(u * 2 * math.pi / .014) * np.sin(v * 2 * math.pi / .014)) > -.2))
            f = body * (~gap) * (.42 + .58 * pat) * strength * math.exp(-i / 22) * g.uniform(.7, 1); cy, cx = int(q[1] * px), int(q[0] * px); ix = np.ix_(np.arange(cy - R, cy + R + 1) % n, np.arange(cx - R, cx + R + 1) % n); o[ix] = np.maximum(o[ix], f * dust[ix])
    return o
def tracks(n, tile, count, gauge, width, seed, value=(.4, 1), bend=.05, length=(4, 12), lanes=2, step_m=.12):
    """Parallel wheel tracks. gauge, width and length in meters."""
    g = np.random.default_rng(seed); P = []
    for _ in range(count):
        p = g.random(2) * tile; a = g.uniform(0, 2 * math.pi); L_ = g.uniform(*length); k = int(L_ / step_m); w = 0; Q = []; v = g.uniform(*value)
        for _i in range(k): w = w * .93 + g.normal(0, bend * .2); a += w; p = p + step_m * np.array([math.cos(a), math.sin(a)]); Q.append((p[0], p[1], a))
        Q = np.array(Q); nx, ny = -np.sin(Q[:, 2]), np.cos(Q[:, 2])
        for i in range(lanes): o = (i / max(lanes - 1, 1) - .5) * gauge; q = np.stack([Q[:, 0] + nx * o, Q[:, 1] + ny * o], 1) / tile; vv = v * g.uniform(.8, 1); P += [(q[j:j + 7], width * n / tile, vv * math.sin(math.pi * min(1, .06 + (j + 3) / k)) ** .5) for j in range(0, k - 6, 6)]
    return lines(n, P, None, 1)
def puddles(u): return 1 - (1 - u) ** (1 / 2.2)                             # how much of the floor is under water grows gently with the wetness slider
@mat
def concrete_polished_m(n=4096, tile=16.0):
    """What makes the floor look like one big building floor instead of a repeated tile, 16 m: 4 m slabs with sawn joints, chipped edges and dirt along them, long cracks, tire marks, spills, footprints, wheel tracks, places where water collects."""
    s = 1100; px = tile / n; x, y = grid(n); k = 4; ax, ay = x * k, y * k; dx = np.minimum(ax % 1, 1 - ax % 1) * tile / k; dy = np.minimum(ay % 1, 1 - ay % 1) * tile / k; g = np.random.default_rng(s); T = g.normal(0, 1, (k, k)).astype(np.float32); G = g.normal(0, 1, (k, k)).astype(np.float32); ix, iy = np.floor(ax).astype(int) % k, np.floor(ay).astype(int) % k; slab, sheen = T[iy, ix], G[iy, ix]
    n1 = noise(n, 1.0, 40, 900, s + 1); n2 = noise(n, 1.4, 4, 90, s + 2); low = noise(n, 1.5, 1, 8, s + 3); d = np.minimum(dx, dy); chip = np.clip(step(1.15, 2.6, n1 + .35 * n2), 0, 1); half = .0032 + .013 * chip; joint = step(half + px * .9, half - px * .4, d); chipped = joint * step(.0045, .009, d)
    crk = np.zeros((n, n), np.float32); P = []
    for i in range(7):                                                      # shrinkage cracks start at joints and wander across a slab
        a = g.uniform(0, 2 * math.pi); p = np.array([g.integers(0, k) / k, g.random()]) if i % 2 else np.array([g.random(), g.integers(0, k) / k]); a = (0 if i % 2 else math.pi / 2) + g.normal(0, .5); q = [p.copy()]
        for _ in range(int(g.uniform(40, 90))): a += g.normal(0, .22); a = a * .96 + ((0 if i % 2 else math.pi / 2)) * .04; p = p + .0032 * np.array([math.cos(a), math.sin(a)]); q.append(p.copy())
        P.append((np.array(q), .9, 1.0))
    crk = lines(n, P, None, 2); crk = blur(warp(crk, 3.2 * noise(n, 1.6, 50, 260, s + 30) + 9 * n2, 3.2 * noise(n, 1.6, 50, 260, s + 31) + 9 * noise(n, 1.4, 4, 90, s + 32)), .55) * (.45 + .55 * step(-.8, .8, n1)); crk = np.clip(crk * 1.25, 0, 1)
    near = np.exp(-d / .035) * (.35 + .65 * step(-1, 1.4, n1 + n2)) + .5 * np.exp(-d / .22) * step(-.8, 1.6, n2); near += blur(crk, 7) * 1.5
    tire = blur(tracks(n, tile, 7, .92, .095, s + 5, (.35, 1), .05, (3, 11)), 2.2) * step(-1.1, .9, noise(n, .55, 30, 900, s + 6)) * (.5 + .5 * step(-1.2, .4, n2)); jack = blur(tracks(n, tile, 9, .36, .040, s + 7, (.3, .9), .06, (3, 10)), 1.0) * step(-1, .8, n1); cart = tracks(n, tile, 12, .42, .018, s + 8, (.3, 1), .09, (4, 12)) + tracks(n, tile, 10, .30, .014, s + 9, (.3, 1), .10, (3, 9)); cart = blur(cart, .6) * step(-1.3, .5, n1)
    spill = blobs(n, 15, (.012, .045), s + 10, .55, .10, ring=.55); oil = blobs(n, 9, (.006, .020), s + 11, .4, .25); drops = blobs(n, 150, (.0012, .0045), s + 12, .25, .3, value=(.2, 1)); gum = specks(n, 90, 2.5, 5.5, s + 13, soft=1.2, value=(.45, 1)); feet = soles(n, tile, 16, s + 14); mop = blur(arcs(n, 170, (.03, .075), (1.0, 3.0), (9, 34), s + 15), 3)
    path = step(.35, .95, rank(low + .20 * noise(n, 1.9, 4, 40, s + 34))); a = 1 + .040 * slab + .035 * low - .030 * path - .136 * np.clip(near, 0, 1.3) - .20 * tire - .11 * jack - .05 * cart - .15 * spill - .24 * oil - .10 * drops - .42 * gum - .035 * feet - .22 * crk + .012 * n1 - .30 * joint
    rs = .020 * sheen + .035 * (path - .5) + .10 * np.clip(near, 0, 1) + .055 * tire + .05 * jack + .045 * cart + .10 * spill - .07 * oil + .07 * drops + .12 * gum + .085 * feet + .045 * (mop - .3) + .030 * noise(n, 1.9, 3, 40, s + 33) + .3 * joint + .2 * crk
    dip = noise(n, 1.8, 2, 30, s + 20) + .07 * noise(n, 1.6, 14, 90, s + 21) + .28 * np.exp(-d / .09); bead = specks(n, 1500, 1.2, 6, s + 22, soft=2.0, value=(.25, .62)) * step(-.2, 1.0, dip); w = puddles(rank(dip)); w = np.maximum(w, bead)
    A = np.clip(1 - .96 * joint - .55 * crk - .1 * chipped, 0, 1); out = np.stack([np.clip(a * .5, 0, 1), np.clip(rs + .5, 0, 1), w, A], -1); o8 = np.clip(np.floor(out * 255 + np.random.default_rng(5).random(out.shape, np.float32)), 0, 255).astype(np.uint8); o8[..., 3] = np.clip(A * 255 + .5, 0, 255); write(os.path.join(TEX, "concrete_polished_m.png"), o8); print(f"[tex] concrete_polished_m: albedo x{a.mean():.3f} ({np.percentile(a, 1):.2f}..{np.percentile(a, 99):.2f}) rough {rs.mean():+.3f} ({np.percentile(rs, 1):+.2f}..{np.percentile(rs, 99):+.2f}) joints {(A < .5).mean() * 100:.2f} %", flush=True)

def hblend(a, b, m, la, lb, k=.18):
    """Mixes two photos along their own shapes (the brighter grain wins near the border), so no ghosting shows."""
    w = step(-k, k, (m - .5) * 2 + (lb - la)); return a * (1 - w[..., None]) + b * w[..., None]

# ---------------------------------------------------------------- outside
def _asphalt(n):
    L_ = []
    for name, rot in (("asphalt", 0), ("asphalt2", 1), ("asphalt", 2)): q = np.rot90(photo(name), rot); q = q / blur(lum(q), 60)[..., None]; L_.append(np.ascontiguousarray(twice(resize(q, n // 4), 4)))
    L_[2] = np.roll(L_[2], (n // 8, n // 11), (0, 1)); m1, m2 = rank(noise(n, 1.6, 3, 24, 1201)), rank(noise(n, 1.6, 3, 24, 1202)); nl = lambda q: np.clip(lum(q), 0, 2.5) / 2.5; a = hblend(L_[0], L_[1], step(.30, .70, m1), nl(L_[0]), nl(L_[1])); return hblend(a, L_[2], step(.45, .8, m2), nl(a), nl(L_[2]))
@mat
def asphalt_wet(n=2048, tile=2.5):
    """Parking lot asphalt, 2.5 m: crushed stone in black binder, worn and raveled places, grit. Water comes from the shader and the 20 m map."""
    s = 1200; a = _asphalt(n); l = lum(a); l = l / l.mean(); st_ = step(.75, 1.9, blur(l, .7)); wear = rank(noise(n, 1.7, 2, 30, s + 5)); f = noise(n, 0, 200, 1000, s + 6); grit = step(2.75, 3.3, noise(n, -.2, 200, 800, s + 7)); hole = step(1.5, 2.6, noise(n, .4, 40, 160, s + 8)) * step(.5, .9, wear)
    c = tone(a, (.0405, .0400, .0405), 1.0, .7); c = np.clip(c, .012, .20) * (1 + .22 * (wear - .5) + .05 * f)[..., None]; c = mix(c, C(.16, .155, .145), grit * .55); c = c * (1 - .45 * hole)[..., None]; c = mix(c, C(.052, .047, .040), step(.55, 1, rank(noise(n, 1.2, 4, 120, s + 9))) * (1 - st_) * .35)
    h = 1.15e-3 * blur(np.clip(l, 0, 2.2), 1.1) + 5e-4 * blur(np.clip(l, 0, 2.2), 4) + 1.0e-4 * f - 1.4e-3 * blur(hole, 1.5) + 1.3e-3 * noise(n, 1.8, 2, 18, s + 10) + 3e-4 * grit; r = np.clip(.80 - .16 * st_ - .10 * step(.6, 1, wear) * st_ + .03 * f, .4, .95); save("asphalt_wet", c, normal(h, tile), occlusion(h, tile, (2, 5, 12), .9), r, 0.0)
@mat
def asphalt_wet_m(n=2048, tile=20.0):
    """Parking lot at building scale, 20 m: crack sealer snakes, square repair patches, alligator cracks, oil drips, tire polish, puddles in the ruts."""
    s = 1300; px = tile / n; n1 = noise(n, 1.0, 40, 700, s + 1); n2 = noise(n, 1.7, 3, 40, s + 2); low = noise(n, 1.7, 1, 7, s + 3); x, y = grid(n); snake = cracks(n, 9, s + 4, 260, .0040, .30, 5.2, .010); snake = step(.35, .6, blur(warp(snake, 3 * n2, 3 * noise(n, 1.7, 3, 40, s + 20)), 1.0) + .10 * n1)
    line = cracks(n, 14, s + 5, 200, .0036, .42, 1.1, .05) * (1 - snake); d, i, _ = cells(n, 5200, s + 6); gator = (1 - step(.0004, .0016, d[..., 1] - d[..., 0])) * step(1.3, 1.9, noise(n, 1.7, 2, 12, s + 7) + .15 * n1); crk = np.clip(line + gator * .55, 0, 1); patch = np.zeros((n, n), np.float32); g = np.random.default_rng(s + 8); edge = patch.copy()
    for _ in range(4): w, h = g.uniform(.05, .16, 2); cx, cy = g.random(2); u = np.maximum(np.abs(np.mod(x - cx + .5, 1) - .5) - w / 2, np.abs(np.mod(y - cy + .5, 1) - .5) - h / 2) * tile + .012 * n1; patch = np.maximum(patch, step(.01, -.01, u)); edge = np.maximum(edge, np.exp(-(u / .022) ** 2))
    oil = blobs(n, 26, (.006, .022), s + 9, .55, .5); drip = blobs(n, 170, (.0010, .0035), s + 10, .3, .4, value=(.3, 1)); rut = blur(tracks(n, tile, 7, 1.55, .24, s + 11, (.4, 1), .03, (9, 20)), 6); skid = blur(tracks(n, tile, 4, 1.5, .17, s + 12, (.4, 1), .05, (2, 6)), 1.4) * step(-1, 1, n1); gum = specks(n, 160, .8, 1.8, s + 13, soft=.8, value=(.4, 1))
    a = 1 + .10 * low + .05 * n2 + .02 * n1 - .28 * patch - .58 * snake - .40 * oil - .25 * drip - .28 * skid + .10 * rut - .35 * crk + .8 * gum * .6 - .25 * edge; rs = .05 * snake - .22 * oil - .08 * drip - .07 * rut + .05 * patch - .05 * skid + .03 * n2 + .1 * crk
    dip = noise(n, 1.8, 1, 24, s + 14) + .07 * noise(n, 1.5, 18, 120, s + 15) + .75 * rut - .25 * snake + .4 * step(.0, .05, patch) * (1 - patch); w = puddles(rank(dip)); A = np.clip(1 - .75 * crk - .4 * edge * (1 - snake) - .45 * snake, 0, 1)
    o8 = np.clip(np.floor(np.stack([np.clip(a * .5, 0, 1), np.clip(rs + .5, 0, 1), w, A], -1) * 255 + np.random.default_rng(5).random((n, n, 4), np.float32)), 0, 255).astype(np.uint8); write(os.path.join(TEX, "asphalt_wet_m.png"), o8); print(f"[tex] asphalt_wet_m: albedo x{a.mean():.3f} rough {rs.mean():+.3f}", flush=True)
@mat
def concrete_rough(n=2048, tile=2.0):
    """Unsealed broomed concrete for docks, curbs and walls, 2 m: air pits, sand, rain streak clouds, hair cracks, chips."""
    s = 1400; a = delight(photo("concrete_r", n), n * .08, .25); l = lum(a); b = lum(twice(photo("concrete_r2"))); fb = hp(b, 9); fa = hp(l, 14); f = noise(n, 0, 260, 1000, s); sand = noise(n, -.1, 180, 800, s + 1); cloud = noise(n, 1.7, 2, 40, s + 2); pit = step(2.4, 3.2, noise(n, .1, 60, 260, s + 3)) * step(-.6, .8, noise(n, 1.5, 3, 20, s + 4)); crk = blur(cracks(n, 5, s + 5, 260, .0045, .42, 1.3, .035), .6); stain = blobs(n, 7, (.03, .09), s + 6, .6, .4)
    a = tone(a, (.330, .318, .298), .8, .8) * (np.clip(fb, .5, 1.5) ** .7)[..., None] * (1 + .055 * cloud + .02 * f)[..., None]; a = mix(a, C(.16, .15, .135), step(2.6, 3.4, sand) * .5); a = mix(a, C(.52, .50, .465), step(2.7, 3.4, -sand) * .4); a = a * (1 - .5 * pit - .45 * crk - .16 * stain)[..., None]; a = mix(a, C(.17, .15, .12), step(.6, 1, rank(noise(n, 1.3, 3, 160, s + 7))) * .22)
    h = 7e-4 * (np.clip(fa, .5, 1.5) - 1) * 2 + 3.2e-4 * (np.clip(fb, .5, 1.5) - 1) * 2 + 3.0e-5 * f + 1.4e-4 * noise(n, .6, 60, 500, s + 8) - 1.8e-3 * blur(pit, 1.1) - 1.1e-3 * crk + 6e-4 * cloud; r = np.clip(.86 + .03 * f - .05 * stain + .03 * cloud, .6, .97); save("concrete_rough", a, normal(h, tile), occlusion(h, tile, (2, 5, 14), 1.0), r, 0.0)

# ---------------------------------------------------------------- rust, woods
@mat
def metal_rust(n=1024, tile=1.0):
    """Rusted sheet steel, 1 m: scaly orange and brown layers, dark bare islands with a dull shine. Four photo pieces, turned and mixed, so the half meter of the photos does not show."""
    s = 1500; q = n // 2; a, b = delight(photo("rust", q), 80, .5), delight(photo("rust2", q), 80, .5); A = twice(a); B = roll(twice(b), .13, .31); a2 = roll(twice(np.ascontiguousarray(np.rot90(a, 1))), .29, .17); b2 = roll(twice(np.ascontiguousarray(np.rot90(b, 3))), .41, .37); w = lambda i: step(.40, .60, rank(noise(n, 1.6, 2, 14, s + 20 + i)))
    a = hblend(hblend(A, a2, w(0), lum(A) * 3, lum(a2) * 3), hblend(B, b2, w(1), lum(B) * 3, lum(b2) * 3), w(2), 0, 0, .12); l = lum(a); l = l / l.mean(); bare = step(.80, .55, blur(l, 1.2)) * step(.35, .8, rank(noise(n, 1.6, 3, 60, s + 1))); f = noise(n, .1, 100, 500, s + 2); scale = noise(n, .9, 12, 260, s + 3)
    a = tone(a / np.maximum(blur(a, 90), 1e-3) * a.mean((0, 1)), (.158, .080, .044), 1.0, .62) * (1 + .05 * f)[..., None]; a = np.clip(a, .02, .45); a = mix(a, C(.090, .078, .070), bare * .7); h = 1.9e-4 * blur(np.clip(l, .2, 2), .8) + 1.3e-4 * scale - 1.2e-4 * bare + 2.0e-5 * f; r = np.clip(.88 - .26 * bare + .03 * f, .4, .97); save("metal_rust", a, normal(h, tile), occlusion(h, tile, (2, 5), 1.0), r, bare * .55)
def _wood(name, ph, mean, seed, rough, relief, contrast=1.0, chroma=1.0, n=1024, tile=1.0, pores=.4, wear=.0, ph2=None):
    """Grain runs along U. Pores and dark lines become grooves."""
    a = delight(photo(ph, n), 220, .45)
    if ph2: b = delight(photo(ph2, n), 220, .45); b = np.ascontiguousarray(np.rot90(b)); a = hblend(a, b, step(.45, .75, rank(noise(n, 1.7, 2, 10, seed + 9, ax=.4))), lum(a) / lum(a).mean() * .5, lum(b) / lum(b).mean() * .5)
    l = lum(a); l = l / l.mean(); g_ = noise(n, .5, 6, 500, seed, ax=14); po = step(1.7, 2.8, noise(n, .1, 60, 500, seed + 1, ax=22)) * pores; f = noise(n, 0, 150, 500, seed + 2); scr = scratches(n, 90, .06, .8, seed + 3, 0, .5, .1, (.2, .8)); dirt = step(.5, 1, rank(noise(n, 1.4, 3, 100, seed + 4, ax=2)))
    a = tone(a, mean, contrast, chroma) * (1 + .035 * g_ + .015 * f - .30 * po)[..., None]; a = mix(a, a * .55, dirt * wear); a = mix(a, a * .6 + .16, scr * (.12 + .35 * wear)); groove = np.clip(1 - l, 0, 1); h = relief * (np.clip(l, .3, 1.5) + .12 * g_ - .8 * po - .25 * scr) + relief * .3 * noise(n, 1.4, 2, 12, seed + 5, ax=4); r = np.clip(rough + .10 * groove + .02 * f + .15 * po + .08 * dirt * wear * 2 + .08 * scr - .04 * (g_ > 1), .2, .97); save(name, a, normal(h, tile), occlusion(h, tile, (2, 5), .8), r, 0.0)
@mat
def wood_pallet(): _wood("wood_pallet", "pallet", (.335, .235, .145), 1600, .80, 4.2e-4, 1.0, .9, pores=.6, wear=.55)
@mat
def wood_laminate(): _wood("wood_laminate", "laminate", (.430, .300, .185), 1650, .40, 2.6e-5, .62, .9, pores=.30, wear=.06)
@mat
def wood_dark(): _wood("wood_dark", "dark", (.095, .053, .031), 1700, .42, 6e-5, .85, 1.1, pores=.5, wear=.10)

# ---------------------------------------------------------------- cardboard
def _board(n, tile, s):
    """Brown corrugated board: flutes run along V and just show through the liner. Returns color, height, roughness."""
    q = photo("cardboard", n); b = blur(q, 5) / np.maximum(blur(q, n * .06), 1e-3) * q.mean((0, 1)); fb = np.clip(hp(lum(q), 10), .6, 1.4) ** .28; grain = noise(n, .35, 120, 1000, s + 12); long = noise(n, .7, 40, 700, s + 13, ay=9); x, y = grid(n); k = round(tile / .0078); ph = x * k * 2 * math.pi + .10 * noise(n, 1.4, 2, 12, s); fl = np.cos(ph); f = noise(n, .1, 200, 1000, s + 1); fib = noise(n, .5, 90, 900, s + 2, ax=.28); cloud = noise(n, 1.7, 2, 24, s + 3); fleck = step(2.9, 3.5, noise(n, -.1, 150, 700, s + 4, ax=.5)); hair = blur(scratches(n, 520, .009, .9, s + 5, None, math.pi, .8, (.2, 1)), .5)
    a = tone(b, (.372, .245, .142), .7, .8) * (fb * (1 + .022 * fl + .016 * fib + .026 * grain + .024 * long + .035 * cloud - .30 * fleck - .10 * hair))[..., None]; crush = blobs(n, 7, (.012, .04), s + 6, .7, .8); scuff = blur(scratches(n, 26, .035, 5, s + 7, None, math.pi, .4, (.2, .8)), 1.2) * step(-.4, .8, noise(n, .6, 60, 700, s + 8)); wet = blobs(n, 4, (.03, .08), s + 9, .6, .12, ring=.6); dirt = step(.55, 1, rank(noise(n, 1.3, 3, 200, s + 10)))
    a = mix(a, a * .72 + .13, scuff * .55); a = a * (1 - .10 * wet - .09 * dirt)[..., None]; h = 3.4e-5 * fl + 7e-6 * fib + 4e-6 * f + 3.0e-4 * cloud - 8e-4 * crush; r = np.clip(.86 + .02 * f + .02 * fib - .03 * wet + .04 * scuff, .6, .97); return a, h, r, scuff, f
@mat
def cardboard(n=2048, tile=1.0): a, h, r, sc, f = _board(n, tile, 1800); save("cardboard", a, normal(h, tile), occlusion(h, tile, (3, 8), .6), r, 0.0)
@mat
def cardboard_print(n=2048, tile=1.0):
    """The same board with four prints, each in the middle of a .5 m panel (art/textures/cardboard_print.json, drawn by carton_art.py)."""
    a, h, r, sc, f = _board(n, tile, 1850); p = np.asarray(Image.open(os.path.join(PHOTO, "carton_print.png")).convert("RGBA"), np.float32) / 255; k = blur(p[..., 3], .7); x, _ = grid(n); fl = np.cos(x * round(tile / .0078) * 2 * math.pi); k = k * np.clip(1 - .75 * step(1.6, 2.6, noise(n, .6, 80, 900, 1860)) - .45 * sc - .10 * (fl < -.6) * step(-.2, 1, noise(n, 1, 6, 60, 1861)), .1, 1)
    ink = lin(p[..., :3]) * .8 + .012; a = a * (1 - k[..., None]) + (ink * .82 + a * .18) * k[..., None]; save("cardboard_print", a, normal(h, tile), occlusion(h, tile, (3, 8), .6), np.clip(r - .10 * k, .5, .97), 0.0)

# ---------------------------------------------------------------- soft things
@mat
def leather(n=1024, tile=.5):
    """Brown grained leather for seats and wallets, .5 m."""
    s = 1900; b = delight(photo("leather", n), 90, .1); l = lum(b); l = l / l.mean(); d, _, _ = cells(n, 15000, s, warpn=(noise(n, 1.2, 20, 200, s + 1) * .0012, noise(n, 1.2, 20, 200, s + 2) * .0012)); g_ = step(0, .0035, d[..., 1] - d[..., 0]); crease = lambda c, ln, wd, sp, k: blur(scratches(n, c, ln, wd, k, angle=.35, spread=sp, curve=.8), wd * .45); fold = np.clip(1.5 * crease(30, .17, 4.0, .60, s + 3) + 1.2 * crease(70, .10, 2.6, .9, s + 7) + .8 * crease(160, .035, 1.8, 1.6, s + 8), 0, 1); fold = warp(fold, noise(n, 1.8, 4, 40, s + 9) * .0025, noise(n, 1.8, 4, 40, s + 10) * .0025); wear = step(-.2, 2.4, noise(n, 2.0, 2, 16, s + 4)); f = noise(n, 0, 150, 500, s + 5)
    a = tone(b, (.058, .035, .024), .9, 1.0) * (.80 + .22 * g_ + .02 * f)[..., None]; a = mix(a, a * 1.35 + C(.012, .008, .005), wear * .30); a = a * (1 - .28 * fold)[..., None]; h = 6.5e-5 * blur(g_, .7) + 5e-5 * blur(np.clip(l, .4, 1.6), 1) - 1.8e-4 * fold + 1.2e-4 * noise(n, 1.5, 3, 24, s + 6); r = np.clip(.50 - .10 * wear - .05 * g_ + .10 * fold + .01 * f, .28, .8); save("leather", a, normal(h, tile), occlusion(h, tile, (2, 5), .8), r, 0.0)
@mat
def carpet(n=1024, tile=1.0):
    """Commercial loop carpet, 1 m: blue-gray yarn loops, flecks of lighter yarn, trodden lanes, crumbs."""
    s = 1950; b = delight(photo("carpet", n), 60, .1); l = lum(b); l = np.clip(l / l.mean(), .2, 2.2); x, y = grid(n); k = 200; row = np.floor(y * k); u = x * k * .5 + .5 * (row % 2) + .10 * noise(n, 1, 20, 300, s); lu, lv = np.abs(u % 1 - .5) * 2, np.abs((y * k) % 1 - .5) * 2; loop = np.sqrt(np.clip(1 - lu ** 2 * .9 - lv ** 2 * .7, 0, 1)); g_ = np.random.default_rng(s); yarn = g_.normal(0, 1, (k, k // 2 + 1))[row.astype(int) % k, np.floor(u).astype(int) % (k // 2)]; tread = step(.35, 1, rank(noise(n, 1.0, 4, 30, s + 1))); crumb = specks(n, 110, .8, 1.8, s + 2)     # nothing large here: one stain per meter would show as a grid
    a = tone(b, (.080, .084, .096), .55, .8) * (.62 + .55 * loop)[..., None] * (1 + .10 * yarn + .5 * (yarn > 2.0))[..., None]; a = a * (1 - .10 * tread)[..., None]; a = mix(a, C(.32, .28, .22), crumb * .4); h = (6.5e-4 - 2.6e-4 * tread) * loop + 1.4e-4 * blur(l, 1) + 6e-4 * crumb; save("carpet", np.clip(a, .012, .5), normal(h, tile, amp=.8), np.clip(.45 + .55 * loop, 0, 1), np.clip(.95 + .02 * yarn * 0 - .04 * tread, .8, 1), 0.0)
@mat
def paper(n=512, tile=.5):
    """White office paper that has been handled: soft bends, a few faint kinks, fibers, .5 m."""
    s = 1980; soft = noise(n, 2.2, 2, 12, s + 1); bend = noise(n, 1.6, 4, 30, s + 2); kink = np.exp(-np.abs(noise(n, 1.8, 3, 40, s + 3)) / .035) * step(.3, 1.6, noise(n, 1.4, 3, 14, s + 4)); f = noise(n, .2, 60, 256, s + 5); h = 1.5e-3 * soft + 2.4e-4 * bend - 7e-5 * blur(kink, .8) + 3e-6 * f
    a = solid(n, (.690, .675, .632)) * (1 + .012 * f - .018 * kink)[..., None]; a = a * (1 - .05 * step(.6, 1, rank(noise(n, 1.5, 2, 40, s + 6))))[..., None]; save("paper", a, normal(h, tile), np.ones((n, n), np.float32), np.clip(.88 + .02 * f + .02 * kink, .7, 1), 0.0)

@mat
def soil(n=1024, tile=1.0):
    """Loose garden soil, 1 m: clods, crumbs and grains piled on each other, small stones, straw, damp patches. Made without a photo."""
    s = 2100; g = np.random.default_rng(s); wx, wy = noise(n, 1.0, 8, 160, s) * .0030, noise(n, 1.0, 8, 160, s + 1) * .0030; h = 6e-3 * noise(n, 1.8, 2, 14, s + 2); tint = np.zeros((n, n), np.float32); stone = np.zeros((n, n), np.float32); kind = np.zeros((n, n), np.float32)
    for k, amp, share, st in ((420, .0150, .55, .05), (2600, .0072, .75, .05), (15000, .0032, .85, .02), (70000, .0013, .95, .0)):
        d, i, _ = cells(n, k, s + k, k=2, warpn=(wx, wy)); i0 = i[..., 0]; r = .62 / math.sqrt(k); here = (g.random(k) < share)[i0]; size = g.uniform(.65, 1.15, k)[i0]; q = d[..., 0] / (r * size); gap = step(.02, .22, (d[..., 1] - d[..., 0]) / r); dome = np.sqrt(np.clip(1 - q * q, 0, 1)) * gap * here; top = h + dome * amp * g.uniform(.5, 1.1, k)[i0] - .25 * amp; up = (top > h) & (dome > .02); is_st = (g.random(k) < st)[i0] & up; h = np.where(up, top, h); tint = np.where(up, g.normal(0, 1, k)[i0], tint); kind = np.where(is_st, 1.0, np.where(up, 0.0, kind)); stone = np.where(is_st, g.uniform(0, 1, k)[i0], stone)
    st = blur(kind, .7); f = noise(n, .2, 120, 500, s + 5); h = h + 2.6e-4 * f * (1 - .8 * st); low = blur(h, 5) - h; damp = step(.35, 1, rank(noise(n, 1.8, 1, 12, s + 6))); a = solid(n, (.066, .044, .029)) * (1 + .20 * tint * (1 - st) + .12 * f)[..., None]; a = a * np.clip(1 - 130 * low, .42, 1.35)[..., None]
    a = mix(a, mix(np.broadcast_to(C(.150, .128, .102), a.shape), C(.255, .235, .205), stone) * (1 + .10 * f)[..., None], st); straw = blur(scratches(n, 130, .020, 1.7, s + 7, None, math.pi, .8, (.4, 1)), .6); a = mix(a, C(.215, .150, .078), straw * .75); h = h + .0011 * straw; bits = specks(n, 260, .8, 2.4, s + 8); a = mix(a, C(.30, .27, .22), bits * .5)
    a = a * (1 - .32 * damp)[..., None]; r = np.clip(.95 - .22 * damp - .16 * st + .02 * f - .08 * straw, .5, .98); save("soil", a, normal(h, tile), occlusion(h, tile, (2, 5, 14), 1.5), r, 0.0)

if __name__ == "__main__":
    for k in sys.argv[1:] or REG: t = time.time(); REG[k](); print(f"      {k} {time.time() - t:.1f} s", flush=True)
