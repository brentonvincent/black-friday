"""Turns the drawn package sheet into game textures: print on real carton, film and paper labels.
  python3 art/textures/pkg_art.py  &&  ~/gen3d/.venv/bin/python art/textures/pkg_finish.py      -> art/out/tex/pkg_atlas_{a 4096, n 2048, orm 2048}.png
Cartons: gloss varnish, worn corners and edges, faint dents. Bags: crinkled film, tight pleats at the seals. Cans: beads of the can show through the paper label, lap seam at u = 0. Bottles: film labels.
Relief is in meters; every face knows its natural size, so slopes are right although the art is stretched to fill its cell."""
import json
import numpy as np, cv2
from scipy import ndimage as ndi
from texlib import *
from sign_finish import field, spread, crease, zlib_seed, rank_small, TMP
J = json.load(open(os.path.join(HERE, "pkg_atlas.json"))); N = J["size"]
ROUGH = {"box": .37, "bag": .25, "can": .43, "jar": .40, "bottle": .33, "jug": .33, "spray": .33, "blister": .30, "bottle_flat": .34, "jug_flat": .34}
BOARD = np.array([.50, .455, .385], np.float32)                               # raw board where the print has rubbed off
def load():
    o = np.zeros((N, N, 3), np.float32); al = np.zeros((N, N), np.float32); b = N // 8
    for r in range(8): a = np.asarray(Image.open(os.path.join(TMP, f"pkg_row{r}.png")).convert("RGBA"), np.float32) / 255; q = lambda z: cv2.resize(z, (N, b), interpolation=cv2.INTER_AREA); A = q(a[..., 3]); o[r * b:(r + 1) * b] = q(lin(a[..., :3]) * a[..., 3:]) / np.maximum(A, 1e-4)[..., None]; al[r * b:(r + 1) * b] = A
    return o, al
def normals(ht, mx, my): ht = ndi.gaussian_filter(ht, .55); gy, gx = np.gradient(ht); v = np.stack([-gx / mx, gy / my, np.ones_like(ht)], -1); return (v / np.linalg.norm(v, axis=-1, keepdims=True)).astype(np.float32)
def face(c, name, r, a):
    """One printed face at full size. Returns albedo, normal, orm (normal and orm half size)."""
    k = c["kind"]; W, H, D = c["size_m"]; fw, fh = dict(front=(W, H), side=(D, H), top=(D, W), bottom=(D, W), label=(math.pi * W, H))[name]; h, w = a.shape[:2]; hh, ww = h // 2, w // 2; mx, my = fw / ww, fh / hh; sd = zlib_seed(c["id"] + name); g = np.random.default_rng(sd); oy, ox = (int(v) for v in g.integers(0, N // 2 - 300, 2))
    F = lambda n: field(n)[oy:oy + hh, ox:ox + ww]; fine = field("fine")[oy:oy + h, ox:ox + w]; up = lambda q: cv2.resize(q.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR); soft, mid, scr, lng, smear = (F(n) for n in ("soft", "mid", "scr", "long", "smear")); col = .012 + a * .79; rg = np.full((hh, ww), ROUGH[k], np.float32); ht = np.zeros((hh, ww), np.float32); y, x = np.mgrid[0:hh, 0:ww].astype(np.float32); u, v = (x + .5) / ww, (y + .5) / hh
    ex, ey = np.minimum(x + .5, ww - x - .5) * mx, np.minimum(y + .5, hh - y - .5) * my; sm = step(.6, 1, smear); hair = np.clip(scr + .7 * lng, 0, 1)
    if k in ("box", "blister"):
        e = np.minimum(ex, ey); corner = np.exp(-np.hypot(ex, ey) / .012); wear = step(.00035 + .0018 * corner, 0, e - .00045 * np.clip(mid + .6 * soft - .9, -1, 2.5) - .0010 * corner * np.clip(mid + .4, 0, 2)) * step(.1, 1.5, soft + .5 * mid + 1.9 * corner); wear = np.clip(wear, 0, 1) * .75
        dent = np.zeros_like(ht)
        for _ in range(g.integers(0, 3)): cx, cy = g.uniform(.05, .95) * fw, g.choice([g.uniform(0, .12), g.uniform(.88, 1)]) * fh; dent += np.exp(-(((x * mx - cx) / g.uniform(.006, .016)) ** 2 + ((y * my - cy) / g.uniform(.005, .012)) ** 2)) * g.uniform(.3, 1)
        ht += .0010 * min(fw, fh) / .15 * np.sin(math.pi * u) * np.sin(math.pi * v) + 1.4e-4 * soft + 1.0e-5 * mid - .0011 * dent - 2.2e-4 * wear; ht -= .0009 * np.exp(-e / .0009); col = mix(col, BOARD * (1 + .10 * fine)[..., None], up(wear)); l = lum(col); col = mix(col, col * .7 + .16, up(hair * .20) * (.35 + .65 * (l < .3))); rg += .16 * wear + .07 * (sm - .3) + .05 * hair + .012 * mid
        if k == "blister": rg -= .08
    elif k == "bag":
        seal = np.exp(-np.minimum(v, 1 - v) / .13); pl = ndi.gaussian_filter(np.random.default_rng(sd + 1).standard_normal((hh, ww)).astype(np.float32), (hh * .14, 1.5), mode="wrap"); pl /= pl.std(); px, py = x * mx + .0035 * soft, y * my + .0035 * np.roll(soft, 71, 1); fold = np.zeros_like(ht); sharp = np.zeros_like(ht)
        for i in range(46):                                                # flat facets that meet in sharp folds: every fold bends the film along one line, over a limited patch
            c0, c1 = g.uniform(-.05, 1.05) * fw, (g.uniform(0, 1) if i % 2 else g.choice([g.uniform(0, .25), g.uniform(.75, 1)])) * fh; t = g.normal(0, .55) + (math.pi / 2 if i % 3 else g.uniform(0, math.pi)); d = (px - c0) * math.sin(t) - (py - c1) * math.cos(t); r = np.hypot(px - c0, py - c1); R = g.uniform(.022, .085); win = step(R, R * .1, r); q_ = g.uniform(.05, .20) * g.choice([-1, 1]); fold += q_ * win * (np.sqrt(d * d + 4e-7) - .5 * R * .5); sharp = np.maximum(sharp, win * np.exp(-np.abs(d) / .0007) * abs(q_) * 5)
        ht += 4.2e-4 * seal * pl + fold + 9e-4 * soft; bar = (np.minimum(v, 1 - v) < .035); ht += bar * 1.6e-4 * np.sin(v * hh * math.pi / 2.0); rg += .05 * sm + .02 * mid + .05 * bar; col = mix(col, col * .8 + .09, up(np.clip(sharp, 0, 1)) * .5)
    else:
        ht += 2.2e-5 * mid + 8e-5 * soft; rg += .06 * (sm - .3) + .05 * hair
        if k == "can": b = step(.20, .26, v) * step(.80, .74, v); ht += b * 1.5e-4 * (.5 + .5 * np.cos(v * H / .0062 * 2 * math.pi)); rg += .02 * mid
        if name == "label": lap = np.exp(-np.minimum(u, 1 - u) * fw / .0011); ht += 1.3e-4 * step(.985, .99, u); col = mix(col, col * .72, up(lap) * .5); edge = step(.0010, .0002, ey) * step(-.5, 1.2, mid + soft); col = mix(col, BOARD * 1.1, up(edge) * (.6 if k in ("can", "jar") else .15))
        if k in ("bottle_flat", "jug_flat"): ht += 6e-4 * np.sin(math.pi * u) - 5e-4 * np.exp(-np.minimum(ex, ey) / .004)
        l = lum(col); col = mix(col, col * .7 + .14, up(hair * .16) * (.35 + .65 * (l < .3)))
    dust = np.clip(rank_small(mid + 1.2 * soft) - .62, 0, 1) * .10 + (.16 * (name == "top")); col = mix(col, np.array([.30, .275, .24], np.float32), up(dust)); rg += .35 * dust; col *= (1 + .010 * fine)[..., None]
    ao = np.clip(1 - .35 * np.exp(-np.minimum(ex, ey) / .0012), 0, 1) if k != "bag" else np.clip(1 - 900 * np.clip(ndi.gaussian_filter(ht, 3) - ht, 0, 1), .55, 1); return np.clip(col, .014, .80), normals(ht, mx, my), np.stack([ao.astype(np.float32), np.clip(rg, .16, .9), np.zeros_like(rg)], -1)
def main():
    a, al = load(); rgb = np.zeros((N, N, 3), np.float32); have = np.zeros((N, N), bool); nr = np.zeros((N // 2, N // 2, 3), np.float32); nr[..., 2] = 1; orm = np.zeros((N // 2, N // 2, 3), np.float32)
    for c in J["cells"]:
        for name, (x, y, w, h) in c["rects"].items():
            x0, y0, x1, y1 = int(x) // 2 * 2, int(y) // 2 * 2, -(-int(math.ceil(x + w)) // 2) * 2, -(-int(math.ceil(y + h)) // 2) * 2; s = (slice(y0, y1), slice(x0, x1)); hs = (slice(y0 // 2, y1 // 2), slice(x0 // 2, x1 // 2)); src = a[s]; solid = al[s] > .97; src = spread(src, solid) if not solid.all() and solid.any() else src
            rgb[s], nr[hs], orm[hs] = face(c, name, (x, y, w, h), src); have[s] = True
    rgb = spread(rgb, have); h2 = have[::2, ::2]; nr = spread(nr, h2); orm = spread(orm, h2); g = lambda z, s: np.clip(np.floor(z * 255 + np.random.default_rng(s).random(z.shape, np.float32)), 0, 255).astype(np.uint8); p = os.path.join(TEX, "pkg_atlas"); write(p + "_a.png", g(srgb(rgb), 1)); write(p + "_n.png", np.clip((nr * .5 + .5) * 255 + .5, 0, 255).astype(np.uint8)); write(p + "_orm.png", g(orm, 2))
    print("[package atlas] albedo mean", rgb[have].mean(0).round(3), "p1..p99", np.percentile(rgb[have], [1, 99]).round(3), "rough", np.percentile(orm[h2][:, 1], [2, 50, 98]).round(2), "steepest 1% slope", round(float(np.percentile(np.hypot(nr[..., 0], nr[..., 1]) / nr[..., 2], 99)), 2))
if __name__ == "__main__": main()
