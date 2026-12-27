"""Pictures of the floating base, all our own, made with numpy:
  car_board    raw concrete with the marks of the boards it was cast in, 4 m tile (24 boards, a seam every 4 m, six holes of the ties)
  car_smooth   the same concrete cast against smooth panels: cover, ceiling, belly, 4 m tile
  car_weather  what 16 m of wall have seen: runs of water, big soft clouds (format: formats.h, `macro`)
  car_plate    tear plate of the trays: raised drops in a calm pattern, 1 m tile
  car_rope     strands of a thick steel cable, greased and rusty, one turn of the lay per tile
  car_island   the island from above: forest, rock, sand; the heights are those of island.py
  car_signs    the few signs of the base, evergreen with white letters (art/maps/carrier/signs.json: name -> [x, y, w, h] pixels, width and height in meters)
Run: tools/room.sh 2 ~/gen3d/.venv/bin/python art/maps/carrier/tex.py [names]   ->  art/out/tex/car_*.png
Then: tools/room.sh 2 build/tools/bfcook art/out/tex data/tex car_"""
import json, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); sys.path.insert(0, os.path.join(ROOT, "art", "map"))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from textures import save, srgb, noise, fbm, sm
N = 2048; M = 4.0; PX = N / M                               # pixels per meter
def normal(h, strength=1.0):
    """Height in meters -> normal picture, +y up."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * PX / 2 * strength; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * PX / 2 * strength; n = np.stack([-gx, gy, np.ones_like(gx)], 2); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
def pores(seed, count, r0, r1):
    """Small air bubbles: how deep the surface is there, 0 to 1."""
    r = np.random.default_rng(seed); a = np.zeros((N, N), np.float32)
    for _ in range(count):
        x, y, q = r.integers(N), r.integers(N), r.uniform(r0, r1) * PX; k = int(q) + 2; yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; e = r.uniform(.7, 1.0); d = np.clip(1.15 - np.hypot(xx * e, yy) / max(q, .6), 0, 1); np.maximum.at(a, ((y + yy) % N, (x + xx) % N), d.astype(np.float32))
    return a
def ties(places, r=.014, cone=.027):
    """Holes of the ties that held the mould together: a flat cone, a hole in its middle."""
    y, x = np.mgrid[0:N, 0:N] / PX; h = np.zeros((N, N), np.float32); dark = np.zeros((N, N), np.float32)
    for u, v in places: d = np.hypot((x - u + M / 2) % M - M / 2, (y - v + M / 2) % M - M / 2); h -= .010 * sm(cone, r * 1.1, d); dark = np.maximum(dark, sm(r * 1.15, r * .8, d))
    return h, dark
def board():
    y, x = np.mgrid[0:N, 0:N] / PX; K = 24; r = np.random.default_rng(11); row = (y / M * K).astype(int) % K; v = (y / M * K) % 1; w = M / K; tone = np.zeros((N, N), np.float32); lift = np.zeros((N, N), np.float32); edge = np.zeros((N, N), np.float32); tilt = np.zeros((N, N), np.float32); near = np.minimum(v, 1 - v) * w
    for i in range(K):
        m = row == i; cuts = np.sort((r.uniform(0, M) + np.array([0, r.uniform(1.6, 2.6)])) % M); u = x[m]; b = np.searchsorted(cuts, u) % 2; tone[m] = np.array([r.normal(0, .055), r.normal(0, .055)])[b]; lift[m] = np.array([r.normal(0, .0009), r.normal(0, .0009)])[b]; tilt[m] = np.array([r.normal(0, .0011), r.normal(0, .0011)])[b] * (v[m] - .5)
        d = np.min(np.stack([np.abs((u - c + M / 2) % M - M / 2) for c in cuts]), 0); edge[m] = np.maximum(edge[m], sm(.006, .0015, d))
    fin = np.clip(noise(N, N, K, 5, 9) * 1.1 + .15, 0, 1); edge = np.maximum(edge, sm(.0065, .0015, near) * (.35 + .65 * fin))          # where the paste ran between two boards a thin ridge stands, elsewhere the joint is a groove
    grain = np.zeros((N, N), np.float32)
    for s, a, c, wc in ((3, .5, 384, 6), (4, .32, 760, 12), (9, .3, 150, 4)): grain += a * noise(N, N, c, s, wc)
    knot = np.clip(noise(N, N, 48, 77, 22) - .62, 0, 1) * 2; big = fbm(N, N, 3, 21, 6, .55); mid = fbm(N, N, 14, 31, 6, .6); por = pores(4, 1500, .0015, .0045); seam = sm(.013, .008, np.minimum(y, M - y)); ho, hd = ties([(x0, y0) for x0 in (1.0, 3.0) for y0 in (.667, 2.0, 3.333)])
    h = lift + tilt + grain * .00032 + edge * (fin - .45) * .0022 + mid * .0006 - por * .0018 - knot * .0006 - seam * .009 + ho
    c = .445 * (1 + tone + .13 * big + .07 * mid + .045 * grain - .05 * knot) * (1 - .22 * edge * (1 - fin)) * (1 - .34 * por) * (1 - .45 * seam) * (1 - .72 * hd); run = np.zeros((N, N), np.float32)
    for x0 in (1.0, 3.0):
        for y0 in (.667, 2.0, 3.333): t = (y - y0) % M; run = np.maximum(run, np.exp(-(((x - x0 + .004 * np.sin(t * 9)) / (.008 + .010 * t)) ** 2)) * np.clip(1 - t / .75, 0, 1) * (t > .0))          # a thin run of rust below every hole
    col = np.stack([c * 1.0, c * (.955 - .02 * big), c * (.89 - .035 * big)], 2) * (1 - run[..., None] * np.array([.10, .20, .30])); save("car_board_a", srgb(np.clip(col, 0, 1))); save("car_board_n", normal(h, 1.0))
    ao = np.clip(1 - .30 * edge * (1 - fin) - .5 * seam - .8 * hd - .35 * por, 0, 1); save("car_board_orm", np.stack([ao, np.clip(.80 + .06 * mid + .03 * grain - .04 * big, 0, 1), np.zeros((N, N))], 2))
def smooth():
    y, x = np.mgrid[0:N, 0:N] / PX; big = fbm(N, N, 3, 61, 7, .55); mid = fbm(N, N, 12, 71, 6, .6); fine = fbm(N, N, 90, 81, 3); por = np.maximum(pores(8, 2600, .0012, .0040), pores(9, 160, .004, .008) * .9); cloud = np.abs(fbm(N, N, 5, 91, 6, .55)); vein = sm(.05, .0, cloud)          # the pale lines between two clouds of cement
    h = mid * .0005 + big * .0010 + fine * .00010 - por * .0024; c = .47 * (1 + .12 * big + .075 * mid + .03 * fine + .05 * vein) * (1 - .36 * por); col = np.stack([c, c * (.957 - .015 * big), c * (.892 - .03 * big)], 2); save("car_smooth_a", srgb(np.clip(col, 0, 1))); save("car_smooth_n", normal(h, 1.0))
    save("car_smooth_orm", np.stack([np.clip(1 - .4 * por, 0, 1), np.clip(.70 + .10 * mid - .08 * vein + .05 * big, 0, 1), np.zeros((N, N))], 2))
def weather():
    n = 1024; big = fbm(n, n, 2, 141, 6, .55); r = np.random.default_rng(16); st = np.zeros((n, n), np.float32)
    for _ in range(110):
        x, y, ln, w, s = r.integers(n), r.integers(n), r.integers(120, 560), r.uniform(1.5, 14), r.uniform(.03, .17); t = np.arange(ln) / ln; off = np.cumsum(r.normal(0, .05, ln))
        for i in range(ln): xs = np.arange(int(-3 * w), int(3 * w) + 1); st[(y + i) % n, (x + xs + int(off[i])) % n] += s * np.exp(-(xs / w) ** 2) * (1 - t[i]) ** .9 * min(1, i / 10)
    st = np.clip(st, 0, .5); save("car_weather_m", np.dstack([.5 * (1 + .17 * big) * (1 - .55 * st), .5 + .06 * big + .05 * st, np.zeros((n, n)), np.ones((n, n))]))
def rope():
    """u runs around the cable, v along it. Six strands, each of many wires, wound to the right."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / n; s = (x * 6 + y * 2) % 1; h = np.sqrt(np.clip(1 - ((s - .5) * 2.02) ** 2, 0, 1)); q = ((x * 6 + y * 2) * 5 - y * 9) % 1; wire = np.sqrt(np.clip(1 - ((q - .5) * 2.0) ** 2, 0, 1)); big, mid = fbm(n, n, 4, 5, 6), fbm(n, n, 24, 6, 5)
    H = h * .030 + wire * h * .005; global PX; k = PX; PX = n / .66; nn = normal(H, 1.0); PX = k; wear = np.clip(.5 + 1.2 * big + .6 * mid, 0, 1) * h
    c = np.stack([.115 + .16 * wear, .072 + .085 * wear, .045 + .045 * wear], 2) * (.35 + .65 * h)[..., None] * (.75 + .25 * wire)[..., None]; save("car_rope_a", srgb(np.clip(c, 0, 1))); save("car_rope_n", nn); save("car_rope_orm", np.stack([np.clip(.25 + .75 * h, 0, 1), np.clip(.62 - .16 * wear + .1 * mid, 0, 1), np.clip(.25 + .4 * wear, 0, 1)], 2))
def plate():
    """Drops every 7 cm, turned left and right by turns, worn bright where boots go; the big stains are in car_weather."""
    n = 1024; k = 14; y, x = np.mgrid[0:n, 0:n] / n * k; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i - .5, y - j - .5; s = np.where((i + j) % 2 == 0, 1, -1); a, b = (u + s * v) * .7071, (u * -s + v) * .7071; d = np.hypot(a / .40, b / .125); drop = np.clip(1 - d ** 2.2, 0, 1); lift = np.sqrt(drop); f = fbm(n, n, 6, 3, 6, .55); g = noise(n, n, 300, 4); scratch = np.clip(noise(n, n, 260, 8, 5) - .55, 0, 1) + np.clip(noise(n, n, 5, 12, 260) - .55, 0, 1)
    tone = .30 + .020 * f + .012 * g - .05 * sm(1.45, 1.0, d) * (1 - drop) + .11 * sm(.35, .95, drop) * (.75 + .5 * np.clip(.5 + f, 0, 1)) + .06 * scratch; col = tone[..., None] * np.array([1.0, .985, .96]); save("car_plate_a", srgb(np.clip(col, 0, 1)))
    h = lift * .0016 + .00012 * g + .0003 * f; m = 1 / n; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * m); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * m); q = np.stack([-gx, gy, np.ones_like(gx)], 2); save("car_plate_n", q / np.linalg.norm(q, axis=2, keepdims=True) * .5 + .5)
    save("car_plate_orm", np.stack([1 - .35 * sm(1.5, 1.0, d) * (1 - drop), np.clip(.56 + .06 * f + .05 * g - .16 * sm(.4, 1, drop) - .1 * scratch, .2, 1), np.full_like(tone, .55)], 2))
def island():
    """The whole island, 2048 x 2048 for 3 km, and crowns of trees, one tile for 60 m."""
    import island as I
    n = 2048; t = np.linspace(-I.EDGE, I.EDGE, n); U, V = np.meshgrid(t, t); H = np.concatenate([I.height(U[i:i + 256], V[i:i + 256], octaves=9) for i in range(0, n, 256)]) * I.HIGH; m = 2 * I.EDGE * I.R / n; gy, gx = np.gradient(H, m); slope = np.hypot(gx, gy); a, b, c = fbm(n, n, 24, 3, 7, .6), fbm(n, n, 90, 5, 5, .7), noise(n, n, 420, 9)
    crown = np.clip(.5 + .55 * b + .45 * c, 0, 1); green = np.array([.012, .030, .009]) + (np.array([.052, .082, .020]) - np.array([.012, .030, .009])) * (crown ** 1.5 * (.55 + .45 * np.clip(.5 + a, 0, 1)))[..., None]; rock = np.array([.155, .118, .088]) * (.75 + .5 * np.clip(.5 + a + .5 * b, 0, 1))[..., None]; sand = np.array([.50, .41, .28]); sea = np.array([.012, .075, .082])
    steep = sm(.78, 1.12, slope + .22 * a + .10 * b)[..., None]; col = green * (1 - steep) + rock * steep; mist = sm(.62, .95, H / I.HIGH + .1 * a)[..., None]; col = col * (1 - .35 * mist) + np.array([.10, .12, .085]) * .35 * mist; beach = sm(9.0, 4.5, H + 5 * a)[..., None]; col = col * (1 - beach) + sand * beach; wet = sm(2.6, .6, H)[..., None]; col = col * (1 - wet) + sea * wet
    save("car_island_a", srgb(np.clip(col, 0, 1))); h = H * .8 + 4.5 * b + 2.5 * c * (1 - steep[..., 0]); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * m); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * m); base = H * .8; gx -= (np.roll(base, -1, 1) - np.roll(base, 1, 1)) / (2 * m) * .6; gy -= (np.roll(base, -1, 0) - np.roll(base, 1, 0)) / (2 * m) * .6; q = np.stack([-gx, gy, np.ones_like(gx)], 2); save("car_island_n", q / np.linalg.norm(q, axis=2, keepdims=True) * .5 + .5)
ADW = "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf"
SIGNS = {                                                   # name: lines, height of the letters in meters, colors. Evergreen boards, white letters, plain words
    "gap": (["MIND THE GAP. ALL 600 M."], .15), "rails": (["HANDRAILS SOLD SEPARATELY."], .20), "anchor": (["DO NOT UNWIND THE ANCHOR."], .16), "ocean": (["LAST EXIT BEFORE THE OCEAN."], .20), "returns": (["RETURNS GO DOWN HERE."], .16), "wind": (["WIND TODAY: YES."], .20),
    "lookout": (["LOOKOUT"], .62), "dispatch": (["DISPATCH"], .62), "sorting": (["SORTING"], .62), "front": (["FRONT DESK"], .34), "landing": (["LANDING DECK"], .62), "hangar": (["HANGAR"], .50), "burner": (["BURNER ROOM"], .30), "west": (["WEST WALK"], .24), "trays": (["EAST TRAYS"], .24), "south": (["SOUTH WALK"], .24), "exit": (["EXIT"], .13)}
def signs():
    W, H, k = 2048, 1024, 240.0; S = Image.new("RGB", (W, H), (12, 60, 48)); d = ImageDraw.Draw(S); at = {}; x = y = 6; deep = 0; g = np.random.default_rng(2)
    for n, (lines, size) in SIGNS.items():
        big = size > .4; q = k * (.50 if big else .92); f = ImageFont.truetype(ADW, int(size * q * 1.38)); f.set_variation_by_axes([32, 760]); w = max(d.textlength(t, f) for t in lines); pad = size * q * .55; w, h = int(w + 2 * pad), int(len(lines) * size * q * 1.55 + pad * .75)
        if x + w + 6 > W: x = 6; y += deep + 8; deep = 0
        assert x + w + 6 <= W and y + h + 6 <= H, n
        back, ink = ((14, 82, 34), (190, 255, 205)) if n == "exit" else ((12, 60, 48), (238, 236, 226)); d.rectangle((x - 3, y - 3, x + w + 3, y + h + 3), fill=back)
        for i, t in enumerate(lines): b = d.textbbox((0, 0), t, f); d.text((x + (w - (b[2] - b[0])) / 2 - b[0], y + (h - (b[3] - b[1])) / 2 - b[1]), t, ink, f)
        at[n] = [x, y, w, h, round(w / q, 4), round(h / q, 4)]; x += w + 8; deep = max(deep, h)
    a = np.asarray(S, np.float32) / 255; wear = np.clip(fbm(1024, 2048, 5, 3, 6, .6, 10) * .5 + .0, -.1, .12); a = a * (1 + wear[..., None]); save("car_signs_a", a); json.dump(dict(size=[W, H], at=at), open(os.path.join(HERE, "signs.json"), "w"), indent=0)
if __name__ == "__main__":
    for n in sys.argv[1:] or ("board", "smooth", "weather", "plate", "rope", "island", "signs"): globals()[n]()
