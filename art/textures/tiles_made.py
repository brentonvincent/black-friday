"""Seamless materials that are built from scratch: coated and bare metals, plastics, rubber, block wall, tiles, cloth, foam, film, glass dirt.
  ~/gen3d/.venv/bin/python art/textures/tiles_made.py [names...]      (no names = all)
Each function documents the physical size of its tile; materials.py holds the same number."""
import sys, math, time
import numpy as np
from texlib import *
REG = {}
def mat(f): REG[f.__name__] = f; return f
def C(*c): return np.array(c, np.float32)
def solid(n, c): return np.broadcast_to(C(*c), (n, n, 3)).copy()

# ---------------------------------------------------------------- coated sheet metal
def coat(name, col, primer, seed, dust, n=1024, tile=.5):
    """Powder coat on sheet steel, 0.5 m: orange peel, rub marks, scratches down to primer and steel, chips, greasy film and dust."""
    peel = noise(n, .3, 70, 190, seed); wav = noise(n, 1.4, 2, 12, seed + 1); film = rank(noise(n, 1.2, 5, 140, seed + 2) + .35 * noise(n, .8, 20, 200, seed + 3)); fine = noise(n, 0, 150, 420, seed + 4)
    hair = scratches(n, 260, .07, .7, seed + 5, None, math.pi, .25, (.15, .7)); mid = scratches(n, 46, .16, 1.1, seed + 6, 0, .5, .12, (.35, 1)); deep = scratches(n, 11, .10, 1.7, seed + 7, .2, 1.2, .2, (.8, 1)); brk = step(-.35, .5, noise(n, .4, 25, 160, seed + 8)); deep = sat(deep * brk * 1.4)
    chipf = noise(n, .8, 60, 300, seed + 9) + .55 * noise(n, 1.0, 5, 24, seed + 10); q = np.quantile(chipf, .9994); chip = step(q, q + .16, chipf); rim = step(q - .22, q, chipf) - chip
    rub = sat(blur(scratches(n, 26, .12, 5, seed + 11, .1, .7, .3, (.2, .8)), 1.6, 5) * step(-.8, 1, noise(n, .6, 40, 200, seed + 12, ax=5)))
    a = solid(n, col) * (1 + .028 * wav + .016 * peel + .014 * fine)[..., None]; dirt = step(.52, 1, film)
    a = a * (1 - .11 * dirt[..., None] * C(.75, .9, 1.15)); a = mix(a, a * .55 + C(.02, .02, .02), rub * .5); lightc = C(*col) * .6 + C(.20, .20, .195)
    vis = .42 + .58 * float(step(.03, .30, lum(C(*col)))); a = mix(a, lightc, (hair * .22 + mid * .30) * vis); steel = sat(deep * .95 * vis + chip * .85); a = mix(a, C(*primer), sat(rim * .8 + mid * .12)); a = mix(a, C(.40, .385, .37) * (1 + .1 * fine)[..., None], steel)
    rust = steel * step(.2, 1.2, noise(n, .8, 30, 200, seed + 13)); a = mix(a, C(.16, .075, .035), rust * .8); d = dust * step(.35, .95, rank(noise(n, 1.3, 3, 150, seed + 14))) * (1 - .8 * sat(mid * 2)); a = mix(a, C(.30, .275, .24), d)
    r = .36 + .02 * wav + .10 * dirt + .12 * hair + .10 * mid + .10 * rub + .9 * d + .012 * fine; r = mix(r, .34 + .4 * rust, steel); r = np.clip(r + .02 * noise(n, 1, 8, 60, seed + 15), .22, .88)
    h = 5.5e-6 * peel + 2.2e-5 * wav - 3.5e-6 * hair - 9e-6 * mid - 3.2e-5 * deep - 6e-5 * chip + 1.2e-5 * rim; nr = normal(h, tile); ao = np.clip(1 - .35 * steel - .10 * dirt, .5, 1)
    save(name, a, nr, ao, r, sat(steel * (1 - rust)))
@mat
def metal_white(): coat("metal_white", (.585, .568, .525), (.30, .30, .295), 100, .10)
@mat
def metal_dark(): coat("metal_dark", (.0275, .0285, .031), (.105, .105, .105), 130, .035)

# ---------------------------------------------------------------- bare metals
@mat
def metal_galv(n=1024, tile=.5):
    """Hot-dip galvanized steel, 0.5 m: zinc crystals of 8 to 25 mm, each with its own shine and fine feathering, white oxide, runs."""
    s = 200; wx, wy = noise(n, 1.2, 6, 60, s) * .0035, noise(n, 1.2, 6, 60, s + 1) * .0035; g = np.random.default_rng(s); k = 1150; pts = g.random((k, 2)).astype(np.float32); d, i, _ = cells(n, k, s, pts=pts, warpn=(wx, wy)); i0 = i[..., 0]
    br, th, ro, tx, ty = g.normal(0, 1, k), g.uniform(0, math.pi, k), g.normal(0, 1, k), g.normal(0, 1, k), g.normal(0, 1, k); x, y = grid(n); dx = np.mod(x - pts[i0, 0] + .5, 1) - .5; dy = np.mod(y - pts[i0, 1] + .5, 1) - .5
    ca, sa = np.cos(th)[i0], np.sin(th)[i0]; u = dx * ca + dy * sa; v = -dx * sa + dy * ca; fe = np.sin((np.abs(v) * 1.0 + np.abs(u) * .55) * 2 * math.pi * 330 + noise(n, 1, 20, 200, s + 2) * .9) * np.exp(-((np.abs(np.abs(u) - np.abs(v)) * 60) ** 2) * .2); edge = 1 - step(0, .0022, d[..., 1] - d[..., 0])
    ox = step(.90, 1.0, rank(noise(n, 1.2, 5, 200, s + 3))); gr = step(.5, 1, rank(noise(n, 1.7, 2, 40, s + 4))); hair = scratches(n, 160, .08, .8, s + 5, None, math.pi, .2, (.2, .9)); mid = scratches(n, 22, .2, 1.2, s + 6, 0, .6, .1, (.4, 1)); fine = noise(n, 0, 120, 420, s + 7)
    a = solid(n, (.565, .575, .585)) * (1 + .085 * br[i0] + .045 * fe + .02 * fine - .05 * edge)[..., None]; a = a * (1 - .16 * gr[..., None] * C(.8, .95, 1.2)); a = mix(a, C(.56, .56, .545), ox * .35); a = mix(a, C(.66, .66, .66), hair * .25 + mid * .35)
    r = np.clip(.40 + .045 * ro[i0] + .02 * fe + .06 * gr + .20 * ox - .08 * mid + .012 * fine, .24, .85); tilt = np.stack([tx[i0], ty[i0]], -1) * .010; h = 2.0e-6 * fe + 3e-5 * noise(n, 1.4, 2, 14, s + 8) - 7e-6 * edge - 5e-6 * mid + 1.6e-6 * fine
    nr = normal(h, tile); nr[..., 0] += tilt[..., 0]; nr[..., 1] += tilt[..., 1]; nr /= np.linalg.norm(nr, axis=-1, keepdims=True); save("metal_galv", a, nr, np.clip(1 - .15 * ox - .1 * edge, 0, 1), r, 1 - .45 * ox)
@mat
def metal_brushed(n=1024, tile=.5):
    """Brushed stainless steel, 0.5 m, grain along U: long fine lines, finger marks, a few dings."""
    s = 230; b = noise(n, .15, 2, 500, s, ax=70) + .55 * noise(n, .1, 20, 500, s + 1, ax=22); b /= b.std(); lo = noise(n, 1.5, 2, 10, s + 2); fp = fingerprints(n, 34, .032, s + 3); smear = step(.35, 1, rank(noise(n, 1.1, 5, 110, s + 4, ax=.6))); hair = scratches(n, 60, .10, .8, s + 5, None, math.pi, .3, (.3, 1))
    a = solid(n, (.555, .545, .528)) * (1 + .055 * b + .015 * lo)[..., None]; a = a * (1 - .10 * smear[..., None]) * (1 - .10 * fp[..., None]); a = mix(a, C(.66, .655, .645), hair * .4); r = np.clip(.27 + .035 * b + .06 * smear + .12 * fp + .10 * hair, .16, .7)
    h = 1.1e-6 * b + 2.4e-5 * lo - 4e-6 * hair; save("metal_brushed", a, normal(h, tile), np.ones((n, n), np.float32), r, 1.0)
@mat
def metal_gun(n=1024, tile=.25):
    """Phosphated and oiled gun steel, 0.25 m: very fine matte grain, faint mottling, oil film, light handling marks."""
    s = 260; f = noise(n, .1, 160, 500, s); m2 = noise(n, .9, 8, 120, s + 1); oil = step(.2, 1, rank(noise(n, 1.1, 6, 120, s + 2))); hair = scratches(n, 120, .06, .7, s + 3, None, math.pi, .25, (.15, .8)); mid = scratches(n, 14, .12, 1.1, s + 4, 0, .5, .1, (.4, 1)); fp = fingerprints(n, 10, .064, s + 5)
    a = solid(n, (.102, .104, .109)) * (1 + .07 * m2 + .06 * f)[..., None]; a = a * (1 - .14 * oil[..., None]); a = mix(a, C(.34, .335, .325), hair * .20 + mid * .42); r = np.clip(.47 + .03 * m2 + .025 * f - .07 * oil - .10 * mid + .05 * fp, .2, .8)
    h = 2.4e-6 * f + 6e-6 * noise(n, 1, 20, 160, s + 6) - 3e-6 * hair - 8e-6 * mid; save("metal_gun", a, normal(h, tile), np.clip(1 - .06 * np.maximum(-f, 0), 0, 1), r, .95)
@mat
def chrome(n=1024, tile=.5):
    """Chrome plating on tube and wire, 0.5 m: polishing swirls, haze, drying spots, rust pinholes."""
    s = 290; sw = scratches(n, 900, .05, .6, s, None, math.pi, .5, (.1, .7)); mid = scratches(n, 40, .10, 1.0, s + 1, None, math.pi, .15, (.4, 1)); haze = step(.45, 1, rank(noise(n, 1.6, 2, 70, s + 2))); fp = fingerprints(n, 22, .032, s + 3); pit = specks(n, 170, .8, 3.4, s + 4) * step(.1, .8, unit(noise(n, 1.4, 2, 12, s + 5))); halo = blur((pit > .4).astype(np.float32), 3.2) * 3
    g = np.random.default_rng(s + 6); x, y = grid(n); spot = np.zeros((n, n), np.float32)
    for _ in range(46):
        c = g.random(2); R = g.uniform(.006, .020); d = np.sqrt((np.mod(x - c[0] + .5, 1) - .5) ** 2 + (np.mod(y - c[1] + .5, 1) - .5) ** 2) / R; spot = np.maximum(spot, g.uniform(.3, 1) * (.35 * (1 - step(.85, 1, d)) + .65 * np.exp(-((d - .92) / .07) ** 2)))
    a = solid(n, (.625, .632, .640)); a = mix(a, a * .82, haze * .35 + spot * .3 + fp * .3); a = mix(a, C(.28, .13, .06), sat(halo * .55)); a = mix(a, C(.12, .05, .025), pit); r = np.clip(.065 + .05 * sw + .09 * mid + .06 * haze + .13 * spot + .09 * fp + .03 * noise(n, 1.2, 4, 60, s + 7), .05, .9); r = mix(r, .82, sat(pit + halo * .5))
    h = 1.5e-5 * noise(n, 1.5, 2, 9, s + 8) - 6e-7 * sw - 3e-6 * mid - 1.2e-5 * pit; save("chrome", a, normal(h, tile), 1 - .4 * pit, r, 1 - sat(pit * .9 + halo * .4))

# ---------------------------------------------------------------- plastics and rubber
def molded(name, col, seed, pebble, wear, dustc, dusta, n=1024, tile=.25):
    """Injection-molded plastic with a pebbled grain, 0.25 m: shiny rubbed spots, whitened scuffs, dust in the grain."""
    d, _, _ = cells(n, int((tile / pebble) ** 2), seed, k=2, warpn=(noise(n, 1, 10, 90, seed + 1) * .002, noise(n, 1, 10, 90, seed + 2) * .002)); peb = step(.0, pebble / tile * .55, d[..., 1] - d[..., 0]); peb = blur(peb, .8); f = noise(n, 0, 120, 420, seed + 3); lo = noise(n, 1.5, 2, 14, seed + 4)
    polish = step(.3, 1, rank(noise(n, 1.2, 5, 90, seed + 5))); sc = scratches(n, 110, .07, .8, seed + 6, None, math.pi, .25, (.2, .9)); patch = step(.6, 1.6, noise(n, 1.3, 3, 26, seed + 7)); scuff = sat(scratches(n, 420, .05, .8, seed + 8, .4, .25, .08, (.2, 1)) * patch); film = step(.2, 1, rank(noise(n, 1.0, 7, 240, seed + 9)))
    a = solid(n, col) * (1 + .02 * lo + .012 * f)[..., None]; w = np.maximum(sc * .35, scuff * .6) * wear; a = mix(a, C(*col) * .55 + C(.27, .27, .265), w); valley = 1 - peb; a = mix(a, C(*dustc), sat(film * (.35 + .65 * valley)) * dusta)
    r = np.clip(.48 - .07 * polish + .07 * valley + .16 * w + .22 * film * dusta * 4 * .5 + .02 * f, .22, .9); h = 1.6e-5 * peb * (1 - .55 * polish) + 1.2e-6 * f + 2.5e-5 * lo - 6e-6 * sc; save(name, a, normal(h, tile), np.clip(1 - .22 * valley, 0, 1), r, 0.0)
@mat
def plastic_black(): molded("plastic_black", (.0195, .0197, .0205), 320, .0011, .45, (.17, .155, .135), .10)
@mat
def plastic_white(): molded("plastic_white", (.640, .622, .580), 340, .0013, .35, (.22, .195, .16), .20)
@mat
def plastic_tint(): molded("plastic_tint", (.720, .720, .715), 360, .0012, .25, (.36, .34, .31), .13)
@mat
def rubber(n=1024, tile=.25):
    """Black rubber (tires, bumpers, casters, belts), 0.25 m: dull, dusty gray scuffs, tiny cracks."""
    s = 380; f = noise(n, .2, 60, 420, s); lo = noise(n, 1.4, 2, 16, s + 1); du = step(.15, 1, rank(noise(n, .95, 7, 260, s + 2))); sc = sat(scratches(n, 300, .05, 1.0, s + 3, .1, .5, .15, (.2, 1)) * step(-.2, 1.2, noise(n, 1.2, 3, 22, s + 4))); ck = cracks(n, 26, s + 5, 60, .005, .5, .8, .05)
    a = solid(n, (.0205, .0200, .0195)) * (1 + .08 * lo + .06 * f)[..., None]; a = mix(a, C(.135, .125, .112), sat(du * .15 + sc * .30)); a = a * (1 - .6 * ck[..., None]); r = np.clip(.80 + .08 * du - .10 * step(.7, 1, rank(lo)) + .02 * f, .5, .97)
    h = 6e-6 * f + 2e-5 * noise(n, .8, 20, 160, s + 6) - 3e-5 * ck - 5e-6 * sc; save("rubber", a, normal(h, tile), 1 - .5 * ck, r, 0.0)
@mat
def foam(n=1024, tile=.25):
    """Expanded polystyrene packing foam, 0.25 m: pressed beads of about 4 mm, dents, gray smudges."""
    s = 400; k = int((tile / .0042) ** 2); d, i, _ = cells(n, k, s, warpn=(noise(n, 1, 12, 80, s + 1) * .001, noise(n, 1, 12, 80, s + 2) * .001)); w = step(0, .0042 / tile * .42, d[..., 1] - d[..., 0]); g = np.random.default_rng(s); t = g.normal(0, 1, k)[i[..., 0]]; lo = noise(n, 1.4, 2, 20, s + 3); dent = step(1.7, 2.6, noise(n, 1.2, 4, 40, s + 4)); dirt = step(.4, 1, rank(noise(n, 1.0, 6, 200, s + 5)))
    a = solid(n, (.735, .735, .72)) * (1 + .018 * t + .012 * lo - .07 * (1 - w))[..., None]; a = a * (1 - dirt[..., None] * .10 * C(.8, .95, 1.2)); r = np.clip(.78 - .10 * w + .1 * dirt, .5, .95); h = 1.8e-4 * w + 5e-5 * t * w + 2e-4 * lo - 9e-4 * dent; save("foam", a, normal(h, tile), np.clip(.72 + .28 * w - .2 * dent, 0, 1), r, 0.0)

# ---------------------------------------------------------------- building surfaces
@mat
def drywall(n=1024, tile=2.0):
    """Rolled wall paint on plasterboard, 2 m: roller stipple, taped joint shadows, scuffs, hand grime."""
    s = 420; st = noise(n, .3, 90, 330, s); f = noise(n, 0, 200, 480, s + 1); lo = noise(n, 1.6, 1, 8, s + 2); cloud = noise(n, 1.5, 3, 40, s + 3); sc = sat(scratches(n, 34, .05, 2.2, s + 4, .05, .4, .2, (.2, .9)) * step(-.6, .8, noise(n, .6, 40, 200, s + 5))); dirt = step(-.6, 2.6, noise(n, 1.9, 2, 60, s + 6))
    a = solid(n, (.545, .528, .485)) * (1 + .018 * cloud + .010 * st + .012 * f)[..., None]; a = a * (1 - dirt[..., None] * .08 * C(.8, 1, 1.25)); a = mix(a, C(.10, .095, .09), sc * .42); hair = scratches(n, 40, .03, .8, s + 7, None, 3.14, .2, (.2, .8)); a = mix(a, C(.70, .69, .66), hair * .4)
    r = np.clip(.74 + .02 * st - .05 * dirt - .12 * sc, .4, .95); h = 5.5e-5 * st + 7e-4 * lo + 1.2e-5 * f - 1e-4 * hair; save("drywall", a, normal(h, tile), np.ones((n, n), np.float32), r, 0.0)
@mat
def cmu_block(n=2048, tile=2.0):
    """Painted concrete block wall, 2 m = 5 blocks x 10 courses in running bond, tooled joints, thick paint over open pores, chips, runs of dirt."""
    s = 440; x, y = grid(n); wob = noise(n, 1.2, 4, 90, s) * .0007; wob2 = noise(n, 1.2, 4, 90, s + 1) * .0007; X = np.mod(x + wob, 1) * 5; Y = np.mod(y + wob2, 1) * 10; row = np.floor(Y).astype(int) % 10; X = X + .5 * (row % 2); col = np.floor(X).astype(int) % 5; fx = (X - np.floor(X)) * .4; fy = (Y - np.floor(Y)) * .2
    ex = np.minimum(fx, .4 - fx); ey = np.minimum(fy, .2 - fy); R = .010; qx, qy = np.maximum(R + .005 - ex, 0), np.maximum(R + .005 - ey, 0); sd = R - np.sqrt(qx ** 2 + qy ** 2); face = step(-.0035, .0035, sd); id = row * 5 + col; g = np.random.default_rng(s); T = g.normal(0, 1, 50)[id]; off = g.normal(0, 1, 50)[id]
    tx, ty = g.normal(0, 1, 50)[id], g.normal(0, 1, 50)[id]; body = noise(n, .55, 60, 700, s + 2); pores = step(1.15, 2.1, noise(n, .35, 170, 620, s + 3) + .35 * noise(n, 1, 20, 120, s + 4)) * face; big = step(2.35, 2.9, noise(n, .3, 60, 190, s + 5) + .3 * body) * face; pit = np.maximum(pores * .7, big)
    joint = 1 - face; drip = sat(noise(n, .9, 3, 90, s + 6, ay=14) * .5 + .1) * step(.3, 1, rank(noise(n, 1.5, 1, 12, s + 7))); dirt = step(.55, 1, rank(noise(n, 1.6, 1, 60, s + 8))); chf = noise(n, 1.1, 14, 220, s + 9) + .45 * noise(n, 1.4, 3, 12, s + 10) + .9 * (1 - step(0, .010, sd)) * face; q = np.quantile(chf, .9972); chip = step(q, q + .16, chf)
    a = solid(n, (.505, .492, .452)) * (1 + .035 * T + .02 * noise(n, 1.4, 2, 30, s + 11) + .02 * body)[..., None]; a = a * (1 - pit[..., None] * .45) * (1 - .13 * joint[..., None] * C(.9, 1, 1.12)); a = a * (1 - dirt[..., None] * .10 * C(.8, 1, 1.25)) * (1 - .15 * drip[..., None] * C(.85, 1, 1.15)); raw = C(.255, .245, .228) * (1 + .22 * body)[..., None]; a = mix(a, raw, chip * .8)
    sc = sat(scratches(n, 26, .05, 3, s + 12, 0, .3, .1, (.3, 1)) * step(-.3, 1, noise(n, .5, 40, 300, s + 13))) * face; a = mix(a, C(.07, .068, .065), sc * .45)
    r = np.clip(.60 + .05 * body + .13 * dirt + .10 * joint + .25 * chip + .1 * pit - .06 * T * .3, .38, .96); h = -.0045 * (1 - face) + .00016 * body - .0010 * pores - .0022 * big + .0004 * off + (fx - .2) * tx * .0022 + (fy - .1) * ty * .003 - .0007 * chip + .0010 * joint * noise(n, .8, 30, 300, s + 14) * .3
    save("cmu_block", a, normal(h, tile), occlusion(h, tile, (2, 6, 16), .75), r, 0.0)
@mat
def corrugated(n=1024, tile=1.2):
    """Ribbed steel sheet (roof deck, wall sheets, shutters), 1.2 m = 8 ribs, ribs run along V, 20 mm deep, factory paint, fasteners every 0.3 m with rust tears."""
    s = 470; x, y = grid(n); u = np.mod(x * 8, 1); t = np.minimum(u, 1 - u) * 2; prof = step(.36, .60, t); groove = np.exp(-((t - 0) / .05) ** 2) * .10; lo = noise(n, 1.4, 2, 16, s); f = noise(n, .2, 80, 400, s + 1); streak = noise(n, .8, 3, 200, s + 2, ay=26); film = step(.4, 1, rank(noise(n, 1.5, 1, 60, s + 3, ay=3)))
    a = solid(n, (.430, .432, .425)) * (1 + .03 * lo + .012 * f)[..., None]; a = a * (1 - film[..., None] * .22 * C(.8, 1, 1.2)) * (1 - .10 * sat(streak)[..., None]) * (1 - .16 * (1 - prof))[..., None]; g = np.random.default_rng(s); screw = np.zeros((n, n), np.float32); tear = np.zeros((n, n), np.float32); ring = np.zeros((n, n), np.float32)
    for i in range(0, 8, 2):
        for j in range(4):
            cx, cy = i / 8, (j + .5) / 4 + g.normal(0, .004); dx = (np.mod(x - cx + .5, 1) - .5) * tile; dy = (np.mod(y - cy + .5, 1) - .5) * tile; d = np.sqrt(dx ** 2 + dy ** 2); screw = np.maximum(screw, 1 - step(.0045, .0055, d)); ring = np.maximum(ring, (1 - step(.0085, .0095, d)) * (1 - screw)); L = g.uniform(.05, .16); tear = np.maximum(tear, g.uniform(.2, 1) * np.exp(-(dx / .006) ** 2) * step(0, .004, dy) * (1 - step(L * .3, L, dy)))
    hair = scratches(n, 70, .08, .8, s + 5, None, 3.14, .2, (.2, .9)); mid = sat(scratches(n, 10, .14, 1.4, s + 6, 1.57, .6, .1, (.6, 1)) * step(-.3, .5, noise(n, .4, 25, 160, s + 7))); tear = sat(tear * (1 + .5 * noise(n, .6, 30, 260, s + 8, ay=6))); a = mix(a, C(.19, .085, .035), tear * .65); a = mix(a, C(.36, .35, .34), mid * .9); a = mix(a, C(.30, .29, .28), screw); a = mix(a, C(.03, .03, .03), ring * .8)
    r = np.clip(.46 + .03 * lo + .16 * film + .28 * tear + .08 * hair - .05 * mid + .01 * f, .25, .9); h = .020 * prof - .0016 * groove + 4e-5 * lo + 6e-6 * f + .003 * screw + .001 * ring - 1.5e-5 * mid; save("corrugated", a, normal(h, tile), np.clip(occlusion(h, tile, (10, 28), .55) * (1 - .3 * ring), 0, 1), r, sat(mid * .9 + screw * .8) * (1 - tear))
@mat
def tile_white(n=1024, tile=1.2):
    """Glazed ceramic tiles 30 x 30 cm, 1.2 m = 4 x 4, gray grout, slight tilt and waviness so reflections break from tile to tile."""
    s = 500; x, y = grid(n); X, Y = x * 4, y * 4; c, w = np.floor(X).astype(int) % 4, np.floor(Y).astype(int) % 4; id = w * 4 + c; fx, fy = (X - np.floor(X)) * .3, (Y - np.floor(Y)) * .3; ex, ey = np.minimum(fx, .3 - fx), np.minimum(fy, .3 - fy); R = .004; q = np.sqrt(np.maximum(R + .0015 - ex, 0) ** 2 + np.maximum(R + .0015 - ey, 0) ** 2); sd = R - q; face = step(-.0009, .0011, sd); g = np.random.default_rng(s); T, tx, ty = (g.normal(0, 1, 16)[id] for _ in range(3))
    lo = noise(n, 1.4, 6, 30, s + 1); f = noise(n, .2, 80, 420, s + 2); film = step(.2, 1, rank(noise(n, 1.15, 4, 160, s + 3))); ck = cracks(n, 3, s + 9, 26, .006, .22, .8, .02) * face * .7; hair = scratches(n, 130, .05, .7, s + 5, None, 3.14, .3, (.1, .7)); smear = step(.5, 1, rank(noise(n, 1.2, 2, 80, s + 6, ax=.4)))
    a = solid(n, (.640, .632, .600)) * (1 + .022 * T + .008 * lo + .006 * f)[..., None]; a = a * (1 - .12 * film[..., None] * C(.85, 1, 1.2)); grout = C(.235, .222, .200) * (1 + .18 * noise(n, .8, 30, 300, s + 7))[..., None]; near = np.exp(-np.maximum(sd, 0) / .004); a = a * (1 - .18 * near[..., None] * C(.9, 1, 1.15)); a = mix(grout, a, face); a = a * (1 - .5 * ck[..., None])
    r = np.clip(.13 + .10 * film + .07 * smear + .08 * hair + .01 * f, .07, .6); r = mix(.88, r, face); h = -.0014 * (1 - face) + 1.6e-5 * lo + (fx - .15) * tx * .0022 + (fy - .15) * ty * .0022 - 2e-4 * ck; save("tile_white", a, normal(h, tile), mix(.62, 1, face) * (1 - .4 * ck), r, 0.0)

# ---------------------------------------------------------------- cloth
def weave(name, col, seed, threads, dustc, dusta, fuzz, n=1024, tile=.25):
    """Heavy canvas weave, 0.25 m: two-over-two basket of doubled yarns with uneven thickness, twisted fibers, lint."""
    x, y = grid(n); wx, wy = noise(n, 1.2, 3, 40, seed) * .0011, noise(n, 1.2, 3, 40, seed + 1) * .0011; X = np.mod(x + wx, 1) * threads; Y = np.mod(y + wy, 1) * threads; i, j = np.floor(X).astype(int) % threads, np.floor(Y).astype(int) % threads; u, v = X - np.floor(X) - .5, Y - np.floor(Y) - .5; g = np.random.default_rng(seed); tw, tf, bw, bf = (g.normal(0, 1, threads).astype(np.float32) for _ in range(4))
    over = (((i // 1) + (j // 1)) % 2 == 0); ha = np.sqrt(np.maximum(1 - (np.abs(u) * 2 / (1.02 + .07 * tw[i])) ** 2, 0)) * (.55 + .45 * np.cos(v * math.pi)); hb = np.sqrt(np.maximum(1 - (np.abs(v) * 2 / (1.02 + .07 * tf[j])) ** 2, 0)) * (.55 + .45 * np.cos(u * math.pi)); hh = np.where(over, ha + .18, hb + .18); lowr = np.where(over, hb, ha) * .45; H = np.maximum(hh, lowr)
    along = np.where(over, noise(n, .3, 40, 500, seed + 2, ay=5) + .6 * np.sin((v * 1.0 + u * 1.5) * 2 * math.pi * 2.0), noise(n, .3, 40, 500, seed + 3, ax=5) + .6 * np.sin((u * 1.0 + v * 1.5) * 2 * math.pi * 2.0)); H = blur(H, .55); yarn = np.where(over, bw[i], bf[j]); lo = noise(n, 1.5, 2, 14, seed + 4); lint = scratches(n, 90, .012, .7, seed + 5, None, 3.14, 1.4, (.2, .9)) * fuzz; dirt = step(.5, 1, rank(noise(n, 1.5, 2, 90, seed + 6)))
    a = solid(n, col) * ((.62 + .42 * H) * (1 + .055 * yarn + .05 * along + .035 * lo))[..., None]; a = mix(a, C(*dustc), sat(dirt * dusta + lint * .30)); r = np.clip(.90 - .05 * H + .03 * dirt, .6, .98); hgt = H * 2.6e-4 + 1.6e-5 * along + 3e-4 * lo; save(name, a, normal(hgt, tile), np.clip(.50 + .52 * H, 0, 1), r, 0.0)
@mat
def fabric_dark(): weave("fabric_dark", (.0285, .0290, .0325), 520, 150, (.16, .15, .135), .05, .8)
@mat
def fabric_tint(): weave("fabric_tint", (.640, .635, .620), 540, 140, (.34, .32, .28), .09, .35)

# ---------------------------------------------------------------- film and glass
@mat
def shrinkwrap(n=1024, tile=1.0):
    """Stretch film around pallets, 1 m: tension folds along U that fan and cross, overlapping layers, haze; alpha = how much it hides."""
    s = 560; wx = noise(n, 1.6, 1, 8, s) * 16; wy = noise(n, 1.6, 1, 8, s + 1) * 26; r1 = 1 - np.abs(noise(n, .9, 3, 120, s + 2, ax=9)); r2 = 1 - np.abs(noise(n, .7, 6, 200, s + 3, ax=6)); r3 = 1 - np.abs(noise(n, 1.0, 4, 70, s + 4, ax=2.2)); rid = warp(sat(r1) ** 5 * .9 + sat(r2) ** 7 * .55 + sat(r3) ** 6 * .35, wx, wy); amt = .45 + .55 * step(.2, .9, rank(noise(n, 1.4, 1, 10, s + 5))); rid = rid * amt
    x, y = grid(n); lay = np.zeros((n, n), np.float32)
    for k in range(3): e = np.mod(y + .31 * k + .012 * np.sin(2 * math.pi * (x + k * .3)) + .004 * noise(n, 1, 3, 30, s + 6 + k), 1); lay = np.maximum(lay, np.exp(-((e - .5) / .0022) ** 2) * .8) + .10 * (e > .5)
    haze = .5 + .5 * noise(n, 1.2, 2, 50, s + 9) * .4; al = np.clip(.085 + .05 * haze + .42 * sat(rid) ** 1.3 + .30 * np.clip(lay, 0, 1), .05, .85); a = solid(n, (.80, .815, .83)) * (.86 + .14 * sat(rid))[..., None]; r = np.clip(.14 + .06 * haze + .10 * sat(rid), .08, .5); h = 9e-4 * rid + 1.6e-3 * noise(n, 1.6, 2, 16, s + 10) * .4 + 2e-4 * lay; save("shrinkwrap", a, normal(h, tile), np.ones((n, n), np.float32), r, 0.0, alpha=al)
@mat
def glass_dirty(n=1024, tile=2.0):
    """What sits on old window glass, 2 m, V = up: dust film, dried rain runs, wiping arcs, hand prints; alpha = how much it hides."""
    s = 580; dust = rank(noise(n, 1.5, 2, 120, s) + .3 * noise(n, .4, 60, 400, s + 1)); run = np.zeros((n, n), np.float32); g = np.random.default_rng(s); P = []
    for _ in range(80):
        x0, y0, L = g.random(), g.random(), g.uniform(.08, .6); t = np.linspace(0, 1, 18); P.append((np.stack([x0 + np.cumsum(g.normal(0, .0012, 18)), y0 + t * L], 1), g.uniform(1.5, 4.5), g.uniform(.25, 1)))
    rl = lines(n, P); run = sat(blur(rl, .7)); edge = sat(blur((rl > .15).astype(np.float32), 1.5) - (rl > .15) * .8) * 1.6; x, y = grid(n); arc = np.zeros((n, n), np.float32)
    for _ in range(7):
        c = g.random(2); R = g.uniform(.12, .3); d = np.sqrt((np.mod(x - c[0] + .5, 1) - .5) ** 2 + (np.mod(y - c[1] + .5, 1) - .5) ** 2); arc = np.maximum(arc, np.exp(-((d - R) / .035) ** 2) * (.5 + .5 * np.sin(d * 900 + 3 * noise(n, 1, 2, 20, s + 5))) * step(-.2, .6, np.sin(np.arctan2(np.mod(y - c[1] + .5, 1) - .5, np.mod(x - c[0] + .5, 1) - .5) + g.uniform(0, 6))))
    fp = fingerprints(n, 42, .009, s + 6); hand = blur(fingerprints(n, 9, .045, s + 7), 1.2); spots = specks(n, 900, .7, 3, s + 8) * .5; al = np.clip(.05 + .17 * dust ** 2 + .20 * edge - .10 * run + .12 * arc + .16 * fp + .12 * hand + .22 * spots, .015, .7); a = solid(n, (.42, .405, .37)) * (1 + .1 * noise(n, 1, 4, 100, s + 9))[..., None]
    r = np.clip(.05 + .9 * al, .04, .7); h = 1e-4 * noise(n, 1.4, 2, 10, s + 10); save("glass_dirty", a, normal(h, tile), np.ones((n, n), np.float32), r, 0.0, alpha=al)
@mat
def glass_lit(n=1024, tile=1.0):
    """Cold cabinet door, 1 m, V = up: fog and droplets of condensation with cleared runs; alpha = fog, emissive = the lit inside bleeding through."""
    s = 600; fog = .25 + .6 * step(.0, 1, rank(noise(n, 1.1, 3, 90, s))); drops = specks(n, 5200, .8, 5.5, s + 1, value=(.5, 1)); g = np.random.default_rng(s); P = []
    for _ in range(26): x0, y0 = g.random(2); P.append((np.stack([x0 + np.cumsum(g.normal(0, .0016, 20)), y0 + np.linspace(0, g.uniform(.15, .6), 20)], 1), g.uniform(3, 8), 1.0))
    run = sat(blur(lines(n, P), .8)); dr = drops * (1 - run) * step(.1, .7, fog); al = np.clip(.02 + .30 * fog * (1 - .85 * run) * (1 - .5 * dr) + .10 * dr, .01, .6); a = solid(n, (.78, .82, .84)); r = np.clip(.05 + .35 * fog * (1 - run) * (1 - dr), .04, .5); h = 4e-4 * blur(dr, 1.0) + 1.5e-4 * run
    save("glass_lit", a, normal(h, tile), np.ones((n, n), np.float32), r, 0.0, alpha=al, emissive=solid(n, (.62, .80, .92)) * (.55 + .45 * fog * (1 - .6 * run))[..., None])
@mat
def lamps():
    """Tiny glow swatches for the lamp materials."""
    for nm, c in (("lamp_tube", (1, .985, .955)), ("lamp_red", (1, .045, .02)), ("neon_orange", (1, .22, .035))): write(os.path.join(TEX, nm + "_e.png"), np.broadcast_to((srgb(C(*c)) * 255 + .5).astype(np.uint8), (8, 8, 3)).copy())

if __name__ == "__main__":
    for nm in (sys.argv[1:] or list(REG)): t = time.time(); REG[nm](); print(f"   {nm} {time.time() - t:.1f} s", flush=True)
