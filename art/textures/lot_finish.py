"""Finishes the parking lot sheet: weathered metal signs, worn pavement paint, oil, coolant, drips and tire marks (those are made here, by code).
  python3 art/textures/lot_art.py  &&  ~/gen3d/.venv/bin/python art/textures/lot_finish.py      -> art/out/tex/lot_atlas_{a 2048, n, orm, e 1024}.png
Also decal_orm.png: one flat value (no mirror image at all) for anybody's soft dark stains in "blend" mode."""
import json
import sign_finish as S
from texlib import *
J = json.load(open(os.path.join(HERE, "lot_atlas.json"))); N = J["_size"]; S.J, S.N = J, 4096      # the random fields stay as fine as on the big sign sheet
S.KIND.update({"price_board": "panel", "courier_": "paint", "auto_care": "lit", "open_sign": "lit", "tire_ad": "poster", "low_door": "paper", "pickup_": "metal", "row_": "metal", "accessible": "metal", "employee_month": "metal", "tow_away": "metal", "speed_5": "metal", "bay_": "metal", "arrow_": "metal", "paint_": "paint"})

def field(h, w, slope, lo, hi, seed): k = max(h, w); q = noise(k, slope, lo, hi, seed); return q[:h, :w]
def blob(h, w, seed, r=.72, rough=.16, ax=1.0):
    """Signed shape of a spill in 0..1 units: positive inside, wavy like a liquid on rough ground."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1; return r - np.sqrt((u * ax) ** 2 + v ** 2) + rough * field(h, w, 2.6, 1.5, 9, seed) + .012 * field(h, w, 1.2, 12, 90, seed + 1)
def drip(h, w, n, seed, r0, r1, line=False):
    """Loose drops: 0..1 coverage with sharp little edges."""
    g = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32); o = np.zeros((h, w), np.float32)
    for _ in range(n):
        r = r0 + (r1 - r0) * g.random() ** 3; m = r + 3
        if m * 2 >= min(h, w): r, m = min(h, w) * .3, min(h, w) * .3 + 3
        cx = g.uniform(m, w - m); cy = np.clip(h / 2 + (g.standard_normal() * h * .10 if line else g.uniform(-.5, .5) * h), m, h - m); d = np.hypot((x - cx) * g.uniform(.8, 1.2), (y - cy) * g.uniform(.8, 1.2)); a = np.arctan2(y - cy, x - cx); o = np.maximum(o, step(r + 1.2, r - 1.2, d + r * .12 * np.sin(a * g.integers(3, 7) + g.uniform(0, 6))) * g.uniform(.6, 1))
    return o
def edge(h, w, k=6): y, x = np.mgrid[0:h, 0:w]; return step(1, k, np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)).astype(np.float32))       # nothing may touch the rim of its piece
def spill(n, h, w, sd):
    """Returns color, alpha, roughness of one stain."""
    grit = field(h, w, .3, 60, 400, sd + 9); C = lambda *c: np.broadcast_to(np.array(c, np.float32), (h, w, 3)).copy()
    if n.startswith("skid"):
        y, x = np.mgrid[0:h, 0:w].astype(np.float32); u = x / w; mid = h * (.5 + (.16 * np.sin(u * 2.6 - .8) if n.endswith("a") else .13 * np.sin(u * 5.2 + .4))); q = (y - mid) / (h * .165); body = step(1.12, .84, np.abs(q) + .07 * grit); rib = .62 + .38 * (np.cos(q * math.pi * 3.5) > -.35) + .16 * step(.6, 1, np.abs(q)) * (np.abs(q) < 1); lr = np.convolve(np.random.default_rng(sd).standard_normal(w), np.ones(26) / 26, "same"); lr = (lr / lr.std()).astype(np.float32); chat = .84 + .16 * field(h, w, 1.2, 6, 60, sd + 2)
        if n.endswith("b"): chat *= .30 + .70 * step(-.75, .55, np.sin((u + .010 * q) * 2 * math.pi * 15 + 1.1 * lr[None]))
        a = body * rib * chat * step(0, .16, u) * step(1, .55, u) * (.80 + .20 * step(-1.6, .4, grit)) * .74; return C(.013, .0125, .012), np.clip(a * 1.2, 0, .88) * edge(h, w), np.full((h, w), .58, np.float32)
    if n == "drops": a = drip(h, w, 70, sd, 1.5, 11); return C(.016, .013, .010), a * .84 * edge(h, w), np.full((h, w), .26, np.float32)
    if n == "coolant":
        b = blob(h, w, sd, .56, .17); a = step(0, .04, b); rim = np.exp(-(b / .05) ** 2) * a; a = np.maximum(a * (.40 + .32 * rim), drip(h, w, 14, sd + 3, 2, 7) * .5); return C(.085, .210, .040) * (1 - .4 * rim)[..., None], a * edge(h, w), .10 + .10 * rim
    if n == "oil_c":
        l = step(-.2, .9, field(h, w, 1.6, 2, 16, sd)) * np.exp(-((np.arange(h)[:, None] / h - .5) / .13) ** 2).astype(np.float32); a = np.maximum(np.clip(l * .8, 0, .7), drip(h, w, 34, sd + 1, 2, 15, True) * .86); return C(.015, .012, .010), a * edge(h, w) * (.86 + .14 * step(-1.5, .5, grit)), .30 + .22 * (1 - a)
    r = {"oil_a": (.50, .20), "oil_b": (.56, .22), "oil_d": (.52, .18)}[n]; b = blob(h, w, sd, *r); core = step(-.02, .16, b); halo = step(-.34, .10, b + .10 * field(h, w, 1.4, 4, 40, sd + 5)); a = np.clip(.80 * core + .46 * halo * (1 - core), 0, .88) * (.84 + .16 * step(-1.6, .6, grit)); a = np.maximum(a, drip(h, w, 12, sd + 6, 1.5, 8) * .7); c = C(.017, .0135, .0105); ro = .52 - .30 * core
    if n == "oil_b":                                                       # fresh leak on wet ground: thin film at the rim breaks light into weak colors
        t = np.clip((b + .16) / .22, 0, 1.6); f = np.stack([.5 + .5 * np.cos(2 * math.pi * (t * 2.1 + k)) for k in (0, .33, .67)], -1); film = np.clip(np.exp(-((b + .02) / .085) ** 2), 0, 1)[..., None]; c = c + film * f * np.array([.050, .038, .062], np.float32); ro -= .30 * film[..., 0] * (ro - .12)
    return c, a * edge(h, w), np.clip(ro, .10, .6)
def worn(n, c, al, sd):
    """Thermoplastic road paint: cracked, polished by tires in two tracks, gray with dirt."""
    h, w = al.shape; a, b = field(h, w, 1.4, 3, 40, sd), field(h, w, .5, 40, 420, sd + 1); cr = np.abs(field(h, w, 1.1, 8, 60, sd + 2)); u = (np.arange(w) + .5)[None] / w; track = np.exp(-((u - .28) / .13) ** 2) + np.exp(-((u - .74) / .13) ** 2); keep = step(-1.95, -1.45, .75 * a + .85 * b - .32 * track) * step(.012, .045, cr + .05 * (a > .1)); c = c * (.80 + .07 * a - .10 * step(.3, 1.8, b))[..., None] * np.array([1, .985, .95], np.float32); return np.clip(c, .02, .70), al * keep, .62 - .08 * track * np.ones((h, w), np.float32)

def main():
    im = Image.open(os.path.join(S.TMP, "lot_flat.png")).convert("RGBA"); a = np.asarray(im, np.float32) / 255; al = a[..., 3:]; q = lambda x: cv2.resize(x, (N, N), interpolation=cv2.INTER_AREA); c = q(lin(a[..., :3]) * al); al = q(al[..., 0]); flat = np.dstack([c / np.maximum(al, 1e-4)[..., None], al])
    rgb = np.zeros((N, N, 3), np.float32); A = np.zeros((N, N), np.float32); nr = np.zeros((N // 2, N // 2, 3), np.float32); nr[..., 2] = 1; orm = np.zeros((N // 2, N // 2, 3), np.float32); orm[..., 0] = 1; orm[..., 1] = .5; have = np.zeros((N, N), bool); cut = set(J["_cutout"])
    for n, (x, y, w, h) in ((k, v) for k, v in J.items() if not k.startswith("_")):
        s = (slice(y, y + h), slice(x, x + w)); hs = (slice(y // 2, (y + h) // 2), slice(x // 2, (x + w) // 2)); sd = S.zlib_seed(n); dn = lambda z: cv2.resize(z.astype(np.float32), (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        if n in J["_decal"]: c, t, ro = spill(n, h, w, sd); k = dn(step(.01, .22, t)); o = np.stack([k * (.5 if n == "coolant" else .02), 1 - (1 - dn(ro)) * k, np.zeros((h // 2, w // 2), np.float32)], -1); v = None     # see-through things keep most of their mirror image in the renderer (shrink wrap needs that); a stain only darkens, so occlusion switches it off
        elif n in J["_paint"]: c, t, ro = worn(n, S.spread(flat[s][..., :3], flat[s][..., 3] > .85), flat[s][..., 3], sd); ht = dn(t) * 8e-4; v = S.normal_edge(ht, J["_meters"][n][0] / (w // 2)); o = np.stack([np.ones_like(ht), dn(ro), np.zeros_like(ht)], -1)
        else:
            t = flat[s][..., 3]; f = flat[s].copy()
            if n in cut or (t < .5).any(): f[..., :3] = S.spread(f[..., :3], t > .85)
            c, v, o = S.piece(n, f)
            if n not in cut: t = np.ones((h, w), np.float32)
        rgb[s] = c; A[s] = t; orm[hs] = o; have[s] = True
        if v is not None: nr[hs] = v
    rgb = S.spread(rgb, have); h2 = have[::2, ::2]; nr = S.spread(nr, h2); orm = S.spread(orm, h2); g = lambda z, k: np.clip(np.floor(z * 255 + np.random.default_rng(k).random(z.shape, np.float32)), 0, 255).astype(np.uint8); p = os.path.join(TEX, "lot_atlas")
    write(p + "_a.png", np.dstack([g(srgb(rgb), 1), np.clip(A * 255 + .5, 0, 255).astype(np.uint8)])); write(p + "_n.png", np.clip((nr * .5 + .5) * 255 + .5, 0, 255).astype(np.uint8)); write(p + "_orm.png", g(orm, 2)); write(p + "_e.png", g(srgb(np.clip(cv2.resize(rgb, (N // 2, N // 2), interpolation=cv2.INTER_AREA) / .80, 0, 1) ** 1.45), 3)); write(os.path.join(TEX, "decal_orm.png"), np.broadcast_to(np.array([5, 255, 0], np.uint8), (8, 8, 3)).copy()); print("[lot atlas] done: albedo", np.round(rgb[have].mean(0), 3), "range", np.round(np.percentile(lum(rgb), [1, 99]), 3), "rough", np.round(np.percentile(orm[..., 1], [2, 50, 98]), 2))
if __name__ == "__main__": main()
