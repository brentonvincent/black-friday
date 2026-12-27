"""Turns the drawn sign sheet into game textures: real print colors, paper creases, stitches, embossed plates, scuffs, dust.
  python3 art/textures/sign_art.py  &&  ~/gen3d/.venv/bin/python art/textures/sign_finish.py      -> art/out/tex/sign_atlas_{a,n,orm,e}.png
The color sheet is 4096, the others are 2048. _e is the same print seen as a light box (material sign_lit): the white glows, dark film holds the light back. Heights are in meters (each piece knows its natural size), so every relief is true to scale."""
import json, sys
import numpy as np, cv2
from scipy import ndimage as ndi
from texlib import *
J = json.load(open(os.path.join(HERE, "sign_atlas.json"))); N = J["_size"]

# ---------------------------------------------------------------- what each piece is made of (longest matching name start wins)
KIND = {"": "panel", "logo_": "panel", "band_": "lit", "lane_": "lit", "fridge_": "lit", "vending_front": "lit", "claw_marquee": "lit", "photo_sign": "lit", "atm_header": "lit", "exit_sign": "lit", "banner_": "vinyl", "flyer_": "paper", "poster_": "poster", "receipt": "paper", "shopping_list": "paper", "rush_label": "can", "photo_strip": "poster",
        "endcap_": "poster", "shelf_strip_": "paper", "flag_": "card", "tag_": "card", "card_": "card", "cart_flap": "panel", "label_": "sticker", "tape_vc": "sticker", "breaker_": "sticker", "fire_ext": "sticker", "wet_floor": "panel", "dock_": "paint", "floor_": "floor", "park_": "metal", "plate_": "plate", "hazard_": "metal", "hazard_stripe": "sticker", "max_height": "metal", "fire_sign": "metal",
        "bag_": "bag", "plant_tag_": "card", "auto_menu": "panel", "tire_label": "sticker", "drum_label": "sticker", "torque_logo": "sticker", "chalk_": "chalk", "book_spines": "book", "magazines": "poster", "shirt_": "cloth", "laptop_stickers": "sticker", "patch_": "patch", "no_refunds": "paint", "liq_": "paint", "paperbag": "kraft", "name_tag": "panel", "medkit": "panel", "pills_label": "sticker", "battery_label": "can", "ammo_label": "sticker", "claymore_text": "paint", "smoke_label": "sticker", "cash_bill": "paper"}
#        rough, smudge, scratches, dust, crease (m), ripple (m per m)
LOOK = {"panel": (.40, .10, .9, .10, 0, .0006), "lit": (.34, .08, .5, .05, 0, .0004), "vinyl": (.46, .08, .5, .08, 0, .012), "paper": (.70, .05, 0, .03, .0011, .010), "poster": (.40, .10, .35, .03, .0008, .005), "card": (.52, .08, .3, .02, .0003, .003), "sticker": (.42, .12, .7, .06, 0, .0012), "paint": (.74, .04, 0, 0, 0, 0), "floor": (.44, .12, 2.6, .16, 0, 0),
        "plate": (.38, .10, 1.2, .16, 0, .001), "metal": (.42, .10, 1.3, .14, 0, .001), "bag": (.36, .08, .6, .10, .004, .02), "chalk": (.90, .03, 0, 0, 0, 0), "book": (.42, .10, .5, .05, 0, .001), "cloth": (.88, .02, 0, 0, 0, 0), "patch": (.86, .02, 0, 0, 0, 0), "kraft": (.86, .03, 0, .02, .0022, .012), "can": (.26, .08, .7, 0, 0, 0)}
def kind(n): return KIND[max((k for k in KIND if n.startswith(k)), key=len)]

def load():
    out = np.zeros((N, N, 4), np.float32)
    for b in range(4):
        a = np.asarray(Image.open(os.path.join(TMP, f"sign_band{b}.png")).convert("RGBA"), np.float32) / 255; al = a[..., 3:]; c = lin(a[..., :3]) * al; q = lambda x: cv2.resize(x, (N, N // 4), interpolation=cv2.INTER_AREA); al = q(al)[..., None] if q(al).ndim == 2 else q(al); out[b * N // 4:(b + 1) * N // 4] = np.concatenate([q(c) / np.maximum(al, 1e-4), al], -1)
    return out
def spread(rgb, solid):
    """Fills everything that is not solid with the color of the nearest solid pixel, so filtering and compression never pull in foreign colors."""
    i = ndi.distance_transform_edt(~solid, return_distances=False, return_indices=True); return rgb[i[0], i[1]]

def crease(h, w, n, seed, long=True):
    """A few folds: ridges with a sharp tip across the sheet, plus crumpled corners. 0..1"""
    g = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32); s = max(h, w); o = np.zeros((h, w), np.float32); wob = blur(g.standard_normal((h, w)).astype(np.float32), max(3, s / 40)); wob *= s / 160 / max(wob.std(), 1e-6)
    for _ in range(n):
        a = g.uniform(0, math.pi); c = (g.uniform(.1, .9) * w, g.uniform(.1, .9) * h); d = np.abs((x - c[0]) * math.sin(a) - (y - c[1]) * math.cos(a) + wob); t = (x - c[0]) * math.cos(a) + (y - c[1]) * math.sin(a); o += g.uniform(.3, 1) * np.exp(-d / (s * .006 + .8)) * step(1.1, .5, np.abs(t) / (s * g.uniform(.15, .6)))
    return np.clip(o, 0, 1.4)
F = {}                                                                     # sheet-wide random fields, cut to size for every piece
def field(k):
    if not F:
        F["soft"] = noise(N // 2, 1.5, 3, 200, 11); F["mid"] = noise(N // 2, 1.0, 20, 500, 12); F["fine"] = noise(N, .2, 500, 2000, 13); F["scr"] = scratches(N // 2, 3400, .030, .8, 14, None, math.pi, .3, (.15, .9)); F["long"] = scratches(N // 2, 700, .055, 1.1, 15, .1, .5, .2, (.3, 1)); F["smear"] = rank(noise(N // 2, 1.2, 12, 300, 16, ax=.5))
    return F[k]

def piece(n, a):
    """a = linear RGBA of one piece at full size. Returns albedo, normal and orm (both half size)."""
    k = kind(n); ro, smu, scr, dust, cre, rip = LOOK[k]; h, w = a.shape[:2]; x0, y0 = J[n][:2]; hh, ww = h // 2, w // 2; mw = J["_meters"][n][0]; mpp = mw / ww; sd = zlib_seed(n); H = lambda q, s=2: q[y0 // s:y0 // s + h // s, x0 // s:x0 // s + w // s]; up = lambda q: cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR); dn = lambda q: cv2.resize(q, (ww, hh), interpolation=cv2.INTER_AREA)
    c = a[..., :3].copy(); al = a[..., 3]; soft, mid, fine, s1, s2, smear = H(field("soft")), H(field("mid")), field("fine")[y0:y0 + h, x0:x0 + w], H(field("scr")), H(field("long")), H(field("smear"))
    c = .010 + c * .80; ht = np.zeros((hh, ww), np.float32); rg = np.full((hh, ww), ro, np.float32); me = np.zeros((hh, ww), np.float32); y = (np.arange(hh, dtype=np.float32) + .5)[:, None] / hh; hs = min(1.0, mw / .25)                       # tiny things show fewer marks
    sm = step(.55, 1, smear); hair = np.clip(s1 + .8 * s2, 0, 1) * scr * hs * (.25 + .75 * step(-.1, 1.3, mid)); rg += smu * (sm - .3) + .06 * hair + .02 * mid; ht += rip * mw * .10 * soft * (1 if rip else 0)
    if k in ("panel", "lit", "sticker", "metal", "plate", "floor", "bag", "book"):
        l = lum(c); c = mix(c, c * .6 + .20, up(hair) * (.24 if k != "floor" else .42) * (.35 + .65 * (l < .3))); c *= (1 - .07 * up(sm))[..., None]
    if dust and k not in ("lit",): d = dust * (step(.35, .0, y) * .5 + .5 * step(.5, 1, rank_small(mid + 1.2 * soft))) * np.ones((hh, ww), np.float32); c = mix(c, np.array([.30, .275, .24], np.float32), up(d) * .8); rg += .5 * d
    if cre:
        e = crease(hh, ww, 9 if k in ("paper", "kraft", "bag") else 4, sd); ht += cre * min(1, mw / .3) * e; c = mix(c, c * .5 + .34, up(np.clip(e - .35, 0, 1)) * .35); c *= (1 + .012 * fine)[..., None]
    if k in ("paper", "card", "poster"): c = c * np.array([1, .985, .955], np.float32); ht += 1.2e-5 * mid * min(1, mw / .2)
    if k == "kraft": c *= (1 + .05 * fine)[..., None]; ht += 2.5e-4 * blur_edge(mid, 1.5)
    if k == "bag": e = np.abs(mid + .5 * soft); ht += 1.6e-3 * np.exp(-e * 2.2)
    if k == "floor":
        r = np.clip(step(1.2, 2.6, mid + .9 * soft) * .9, 0, 1); c = mix(c, np.array([.10, .095, .085], np.float32), up(np.clip(s2 * 1.1, 0, 1)) * .5 * np.ones((h, w), np.float32)); c = mix(c, c * .45 + .13, up(r)); rg += .2 * r
    if k == "plate":                                                       # pressed characters and rim
        g_ = dn(lum(c)); bg = float(np.median(g_)); e = np.clip(np.abs(g_ - bg) / .10, 0, 1); yy = np.arange(hh) / hh; e *= ((yy > .22) & (yy < .80))[:, None]; e = ndi.gaussian_filter(e, 1.3); m = np.minimum(np.minimum(np.arange(ww)[None], np.arange(ww)[None][:, ::-1]), np.minimum(np.arange(hh)[:, None], np.arange(hh)[::-1][:, None])).astype(np.float32); ht += .0014 * e + .0012 * np.exp(-((m - 4.5) / 1.8) ** 2); w_ = np.clip(e * step(.2, 1.6, mid) * .5, 0, 1); c = mix(c, np.array([.42, .42, .41], np.float32), up(w_) * .7)
    if k in ("metal", "plate"): m = np.minimum(np.minimum(np.arange(w)[None], np.arange(w)[None][:, ::-1]), np.minimum(np.arange(h)[:, None], np.arange(h)[::-1][:, None])).astype(np.float32); e = np.clip(step(9, 0, m) * step(.2, 1.4, up(mid)), 0, 1); c = mix(c, np.array([.20, .10, .055], np.float32), e * .6); rg += dn(e) * .3
    if k == "can":
        sat_ = c.max(-1) - c.min(-1); silver = dn(((sat_ < .05) & (lum(c) > .45)).astype(np.float32)) if n == "rush_label" else np.zeros((hh, ww), np.float32); me = silver; rg = mix(rg, .24, silver)
    if k == "chalk": c = c * (1 + .05 * up(mid))[..., None]; g_ = dn(lum(c)); c = mix(c, np.array([.20, .20, .195], np.float32), up(np.clip(sm * .10 + .04, 0, 1))); rg += 0
    if k == "cloth": t = np.arange(h)[:, None] % 4 < 2; c *= (1 - .06 * (t ^ (np.arange(w)[None] % 4 < 2)))[..., None]; c = mix(c, c * .5, up(step(1.3, 2.4, mid)) * .5)
    if k == "patch": c, ht, rg = stitched(n, c, al, hh, ww, sd, mpp)
    if k == "paint": c *= (1 + .05 * up(mid) + .03 * fine)[..., None]
    nr = normal_edge(ht, mpp); ao = np.clip(1 - .5 * np.clip((ndi.gaussian_filter(ht, 4) - ht) / (4 * mpp), 0, 1), 0, 1); return np.clip(c, .012, .82), nr, np.stack([ao, np.clip(rg, .12, .97), me], -1)

def stitched(n, c, al, hh, ww, sd, mpp, k=1.0):
    """Embroidered patch: diagonal twill ground, satin stitched figure, thick overlocked rim. k = drawing size compared with the atlas (threads get finer in larger drawings)."""
    t_ = k ** .55
    h, w = c.shape[:2]; l = lum(c); y, x = np.mgrid[0:h, 0:w].astype(np.float32); fig = ndi.gaussian_filter((l > .22).astype(np.float32), .8); inside = al > .5; d = ndi.distance_transform_edt(np.pad(inside, 1))[1:-1, 1:-1].astype(np.float32); rim = step(15 * k, 12 * k, d) * inside; g = np.random.default_rng(sd); jit = ndi.gaussian_filter(g.standard_normal((h, w)).astype(np.float32), (1, 6)); jit /= jit.std()
    twill = .5 + .5 * np.sin((x + y * 1.0) * 2 * math.pi / (5.0 * t_)); satin = .5 + .5 * np.sin((y * 1.0 + x * .22 + jit * .5) * 2 * math.pi / (3.2 * t_)); gy, gx = np.gradient(ndi.gaussian_filter(d, 3)); per = (x * -gy + y * gx); ang = np.arctan2(gy, gx); cx, cy = w / 2, h / 2
    s = np.where(np.abs(gx) > np.abs(gy), y, x); over = .5 + .5 * np.sin((s + jit * .35) * 2 * math.pi / (4.0 * t_)); base = np.median(c[inside & (d > 18 * k) & (l < .2)], 0) if (inside & (d > 18 * k) & (l < .2)).any() else c.mean((0, 1)); c = mix(c, base * .80, rim)
    c = c * (1 - .30 * (1 - twill) * (1 - fig) * (1 - rim) - .34 * (1 - satin) * fig * (1 - rim) - .38 * (1 - over) * rim)[..., None]; c = c * (1 + .06 * jit)[..., None]; H = (1.0e-4 * twill * (1 - fig) + (4.5e-4 + 1.6e-4 * satin) * fig) * (1 - rim) + rim * (9e-4 * np.sqrt(np.clip(1 - ((d - 7 * k) / (7.5 * k)) ** 2, 0, 1)) + 1.5e-4 * over); q = lambda z: cv2.resize(z.astype(np.float32), (ww, hh), interpolation=cv2.INTER_AREA)
    return c, q(H), q(.86 - .10 * fig + .04 * rim)
def zlib_seed(n):
    import zlib; return zlib.crc32(n.encode()) & 0xffff
def rank_small(x): lo, hi = -2.2, 2.2; return np.clip((x - lo) / (hi - lo), 0, 1)
def blur_edge(a, s): return ndi.gaussian_filter(a, s)
def normal_edge(h, mpp): gy, gx = np.gradient(ndi.gaussian_filter(h, .6), mpp); v = np.stack([-gx, gy, np.ones_like(h)], -1); return (v / np.linalg.norm(v, axis=-1, keepdims=True)).astype(np.float32)

def main():
    a = load(); rgb = np.zeros((N, N, 3), np.float32); al = np.zeros((N, N), np.float32); nr = np.zeros((N // 2, N // 2, 3), np.float32); nr[..., 2] = 1; orm = np.zeros((N // 2, N // 2, 3), np.float32); orm[..., 0] = 1; orm[..., 1] = .5; have = np.zeros((N, N), bool); cut = set(J["_cutout"]); green = hexlin("#0E5A4A") * .80 + .010
    for n, r in J.items():
        if n.startswith("_"): continue
        x, y, w, h = r; c, q, o = piece(n, a[y:y + h, x:x + w]); s = (slice(y, y + h), slice(x, x + w)); hs = (slice(y // 2, y // 2 + h // 2), slice(x // 2, x // 2 + w // 2)); t = a[y:y + h, x:x + w, 3]
        if n in cut:
            if n.startswith("logo_"): c = mix(np.broadcast_to(green, c.shape), c, t)
            else: c = spread(c, t > .85) if (t > .85).any() else c
        rgb[s] = c; al[s] = t if n in cut else 1; nr[hs] = q; orm[hs] = o; have[s] = True
    rgb = spread(rgb, have); h2 = have[::2, ::2]; nr = spread(nr, h2); orm = spread(orm, h2); g = lambda z, s: np.clip(np.floor(z * 255 + np.random.default_rng(s).random(z.shape, np.float32)), 0, 255).astype(np.uint8); p = os.path.join(TEX, "sign_atlas"); write(p + "_a.png", np.dstack([g(srgb(rgb), 1), np.clip(al * 255 + .5, 0, 255).astype(np.uint8)])); write(p + "_n.png", np.clip((nr * .5 + .5) * 255 + .5, 0, 255).astype(np.uint8)); write(p + "_orm.png", g(orm, 2)); e2 = np.clip(cv2.resize(rgb, (N // 2, N // 2), interpolation=cv2.INTER_AREA) / .80, 0, 1) ** 1.45; write(p + "_e.png", g(srgb(e2), 3)); print("[sign atlas] done: albedo", np.round(rgb[have].mean(0), 3), "range", np.round(np.percentile(lum(rgb), [1, 99]), 3), "rough", np.round(np.percentile(orm[..., 1], [2, 50, 98]), 2))
if __name__ == "__main__": main()
