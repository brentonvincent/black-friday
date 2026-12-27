"""gear_b: paints the two texture sheets of Riot, Heavy, Handler, Marksman and Juggernaut. Started by build.py with the helper Python:
    <venv python> paint.py <sheet> <workdir> [--cpu]
Built on the painter of the weapons (art/weapons/common_paint.py: edge wear, scratches, dust, stickers, engraving), which works at 1:K here, so that everything has the right size on armor.
Added here:
  hard parts   own finishes (molded armor, raw and welded steel, shelf paint), raised and sunk fields from the flat design, weld heat colors, spray stencils, bullet marks
  soft parts   look=dict(kind=...) of a solid: nylon, canvas, leather, webbing, jute, knit, foam, net; with binding, stitch rows, quilting, creases, stains, all following the flat design
Lengths in `look` and in the flat coordinates are real mm, everything of the weapon painter is real mm / K."""
import math, os, sys, time, zlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); sys.path.insert(0, os.path.join(ROOT, "art", "weapons")); sys.dont_write_bytecode = True
import torch, cv2
import common_paint as CP
from common_paint import Painter, RECIPES, COLORS, INK, LABELS, fbm, spread, smooth, sat, lerp, blur, raster, _font, _canvas, _logo, _bars
K = 2.5

RECIPES.update(
    gear_black=dict(base=(.050, .052, .057), metal=0, rough=.50, wear=1.0, grain=.0065, var=.12, dust=1.3, plastic=1, nick=.17),
    gear_grey=dict(base=(.070, .072, .076), metal=0, rough=.52, wear=.7, grain=.0065, var=.10, dust=1.0, plastic=1, nick=.24),
    helmet_black=dict(base=(.026, .027, .030), metal=0, rough=.34, bare=(.115, .112, .105), bare_rough=.55, wear=.85, grain=.0022, var=.08, dust=1.1, chip=1),
    shield_paint=dict(base=(.024, .026, .031), metal=0, rough=.43, bare=(.36, .355, .34), bare_rough=.40, wear=.95, grain=.0045, var=.09, dust=1.0, chip=1),
    foam_black=dict(base=(.021, .021, .022), metal=0, rough=.93, wear=.3, grain=.024, var=.10, dust=1.3, plastic=1, nick=.05),
    webbing=dict(base=(.026, .026, .027), metal=0, rough=.80, wear=.5, grain=.010, var=.12, dust=1.1, plastic=1, nick=.09, weave=1.0),
    raw_steel=dict(base=(.155, .150, .146), metal=.92, rough=.47, bare=(.52, .505, .485), bare_rough=.30, wear=1.1, grain=.0032, lines=.0016, var=.34, dust=.9, patina=.75, oil=.3),
    cut_steel=dict(base=(.30, .29, .28), metal=1, rough=.40, bare=(.58, .565, .55), bare_rough=.27, wear=1.0, grain=.002, lines=.0030, var=.22, dust=.7, patina=.35),
    zinc=dict(base=(.40, .41, .42), metal=.95, rough=.42, bare=(.58, .58, .575), bare_rough=.30, wear=.8, grain=.0014, lines=.0004, var=.20, dust=.9),
    paint_olive=dict(base=(.060, .066, .034), metal=0, rough=.56, bare=(.36, .35, .335), bare_rough=.42, wear=1.15, grain=.0036, var=.14, dust=1.1, chip=1),
    paint_shelf=dict(base=(.41, .396, .348), metal=0, rough=.42, bare=(.27, .255, .235), bare_rough=.46, wear=1.6, grain=.0016, var=.17, dust=2.3, chip=1),
    paint_mask=dict(base=(.022, .022, .023), metal=0, rough=.55, bare=(.34, .33, .32), bare_rough=.45, wear=1.3, grain=.0060, var=.14, dust=1.0, chip=1),
    glass_weld=dict(base=(.006, .022, .012), metal=0, rough=.07, wear=.1, grain=0, var=.02, dust=.5, plastic=1, nick=.02),
    rope=dict(base=(.30, .22, .12), metal=0, rough=.9, wear=.3, grain=.02, var=.2, dust=1.0, plastic=1, nick=.4, weave=1.4),
)
INK.update(rust=(.262, .025, .011), bone=(.62, .60, .54))


# ---------------------------------------------------------------------- stencils and more stickers
SLIT = dict(O=[(.5, 0, 1)], D=[(.46, 0, 1)], R=[(.45, 0, .60)], E=[(.40, 0, 1)], F=[(.40, 0, .62)], U=[(.5, .55, 1)], S=[(.5, 0, 1)], N=[(.27, .42, 1), (.73, 0, .58)], C=[(.52, 0, 1)], G=[(.52, 0, .5)], B=[(.45, 0, 1)], P=[(.45, 0, .62)], A=[(.5, .5, .8)], Q=[(.5, 0, 1)], **{"0": [(.5, 0, 1)], "3": [(.5, 0, 1)], "6": [(.5, 0, 1)], "8": [(.5, 0, 1)], "9": [(.5, 0, 1)], "4": [(.62, .55, .85)], "$": [(.5, 0, 1)], "%": [], "5": [(.5, 0, 1)], "2": [(.5, 0, 1)]})
def stencil(text, px, squeeze=.84, gap=.10):
    """Spray stencil letters: our own cut of the system font, narrow, with bridges. Returns coverage 0..1, cap height = px."""
    from PIL import Image, ImageDraw
    f = _font(px / .727, 820); out = []
    for ch in text:
        if ch == " ": out.append(np.zeros((px, int(px * .30)), np.float32)); continue
        im = Image.new("L", (int(px * 1.6), int(px * 1.5)), 0); ImageDraw.Draw(im).text((int(px * .15), int(px * 1.2)), ch, 255, f, anchor="ls"); a = np.asarray(im, np.float32) / 255; c = np.nonzero(a.max(0) > .3)[0]; a = a[int(px * 1.2) - px:int(px * 1.2), c[0]:c[-1] + 1]; w = max(3, int(a.shape[1] * squeeze)); a = cv2.resize(a, (w, px), interpolation=cv2.INTER_AREA); g = max(2, int(px * gap))
        for cx, y0, y1 in SLIT.get(ch, []): x = int(cx * w - g / 2); a[int(y0 * px):int(math.ceil(y1 * px)), max(0, x):x + g] = 0
        out += [a, np.zeros((px, int(px * .10)), np.float32)]
    return np.concatenate(out[:-1], 1)


def big_sale(w, h, k):
    """Torn-off sign corner: orange square with a percent sign and the store's words."""
    im, d = _canvas(w, h, k, (242, 118, 46), 1.0); m = h * k; W = w * k; f = _font(m * .30, 850); d.text((W / 2, m * .38), "FINAL", (243, 238, 226), f, anchor="ms"); d.text((W / 2, m * .66), "SALE", (243, 238, 226), _font(m * .34, 850), anchor="ms"); d.rectangle([0, m * .76, W, m], fill=(14, 90, 74)); d.text((W / 2, m * .92), "ALL SALES FINAL", (243, 238, 226), _font(m * .098, 700), anchor="ms"); return im


def doorbuster(w, h, k):
    im, d = _canvas(w, h, k, (243, 238, 226), .8); m = h * k; W = w * k; d.rectangle([0, 0, W, m * .52], fill=(242, 118, 46)); f = _font(m * .36, 850); f = _font(m * .36 * min(1, W * .90 / f.getlength("DOORBUSTER")), 850); d.text((W / 2, m * .40), "DOORBUSTER", (243, 238, 226), f, anchor="ms"); f = _font(m * .20, 700); f = _font(m * .20 * min(1, W * .88 / f.getlength("WHILE SUPPLIES LAST")), 700); d.text((W / 2, m * .80), "WHILE SUPPLIES LAST", (24, 24, 26), f, anchor="ms"); return im


def load_limit(w, h, k):
    """What is printed on the uprights and shelves of the store."""
    im, d = _canvas(w, h, k, (222, 160, 26), .5); m = h * k; W = w * k; d.rectangle([m * .06, m * .06, W - m * .06, m * .94], outline=(20, 20, 20), width=max(1, int(m * .035))); f = _font(m * .30, 850); f = _font(m * .30 * min(1, W * .82 / f.getlength("MAX LOAD 180 LB")), 850); d.text((W / 2, m * .48), "MAX LOAD 180 LB", (20, 20, 20), f, anchor="ms"); f = _font(m * .17, 700); f = _font(m * .17 * min(1, W * .82 / f.getlength("DO NOT CLIMB ON SHELF")), 700); d.text((W / 2, m * .78), "DO NOT CLIMB ON SHELF", (20, 20, 20), f, anchor="ms"); return im


def garden_tag(w, h, k):
    """Price tag of the garden center."""
    im, d = _canvas(w, h, k, (243, 238, 226), 1.0); m = h * k; W = w * k; d.rectangle([0, 0, W, m * .26], fill=(14, 90, 74)); d.text((W / 2, m * .19), "GARDEN", (243, 238, 226), _font(min(m * .15, W * .16), 750), anchor="ms"); d.text((W / 2, m * .56), "$24", (24, 24, 26), _font(min(m * .30, W * .36), 850), anchor="ms"); d.text((W / 2, m * .74), "CAMO NET 6X10", (40, 40, 42), _font(min(m * .10, W * .105), 650), anchor="ms"); _bars(d, W * .12, m * .80, W * .76, m * .13, 24); return im


def ammo_plate(w, h, k):
    im, d = _canvas(w, h, k, (206, 178, 40), .3); m = h * k; W = w * k; f = _font(m * .34, 850); f = _font(m * .34 * min(1, W * .9 / f.getlength("BULK PACK")), 850); d.text((W / 2, m * .44), "BULK PACK", (24, 24, 20), f, anchor="ms"); f = _font(m * .22, 700); f = _font(m * .22 * min(1, W * .9 / f.getlength("400 CT  7.5 MM")), 700); d.text((W / 2, m * .80), "400 CT  7.5 MM", (24, 24, 20), f, anchor="ms"); return im


LABELS.update(big_sale=big_sale, doorbuster=doorbuster, load=load_limit, garden=garden_tag, bulk=ammo_plate)


class GearPainter(Painter):
    def __init__(s, name, work, cpu=False):
        super().__init__(name, work, cpu); z = np.load(os.path.join(work, name + ".npz")); uv = z["uv"].astype(np.float64); uv = np.stack([uv[..., 0] * s.W, (1 - uv[..., 1]) * s.H], 2); s.flat = s.t(raster(uv, z["prm"], z["prm"] * 0, z["sid"], z["cid"], z["mm"], s.H, s.W)[4])
        S = s.spec["solids"]; s.look = [x.get("look") or {} for x in S]; s.outl = [x.get("outline") for x in S]; s.mat = ["wood_cloth" if m == "cloth" else m for m in s.mat]; o = np.argsort(s.sid_np, kind="stable"); b = np.searchsorted(s.sid_np[o], np.arange(len(S) + 1)); s.of = [s.t(o[b[i]:b[i + 1]]) for i in range(len(S))]
        glass = [i for i, m in enumerate(s.mat) if m.startswith("glass")]
        for i in glass: j = s.of[i]; s.ao[j] = 1; s.cav[j] = 0; s.edge[j] = 0; s.edge3[j] = 0; s.cav12[j] = 0; s.edge12[j] = 0      # panes were moved away for the bake

    # ------------------------------------------------------------------ helpers on the flat design
    def only(s, m):
        """Marks meet only the parts of the person they were made for."""
        o = super().only(m)
        if m.get("group"): g = torch.tensor([any(p.startswith(q) for q in m["group"]) for p in s.part], device=s.dev)[s.sid]; o = g if o is None else o & g
        return o

    def border(s, x, y, poly):
        """Distance to the outline (positive inside) and the way along it, both in mm."""
        P = torch.tensor(poly, dtype=torch.float32, device=s.dev); B = torch.roll(P, -1, 0); e = B - P; L = e.norm(dim=1).clamp(min=1e-6); st = torch.cat([torch.zeros(1, device=s.dev), torch.cumsum(L, 0)[:-1]]); best = torch.full_like(x, 1e9); way = torch.zeros_like(x); c = torch.zeros(len(x), dtype=torch.bool, device=s.dev)
        for a in range(0, len(x), 200_000):
            q = torch.stack([x[a:a + 200_000], y[a:a + 200_000]], 1)[:, None] - P[None]; t = ((q * e).sum(2) / (L * L)).clamp(0, 1); d = (q - e * t[..., None]).norm(dim=2); m, j = d.min(1); best[a:a + 200_000] = m; way[a:a + 200_000] = st[j] + t.gather(1, j[:, None])[:, 0] * L[j]
        for (x0, y0), (x1, y1) in zip(P.tolist(), B.tolist()):
            if y0 != y1: c ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
        return torch.where(c, best, -best), way

    # ------------------------------------------------------------------ raised and sunk fields: known before the wear is painted, so it follows their edges
    def paint(s):
        s.rel = torch.zeros(s.N, device=s.dev); s.foot = torch.zeros(s.N, device=s.dev); s.hole = torch.zeros(s.N, device=s.dev)
        for k, lk in enumerate(s.look):
            for q in lk.get("fields", []):
                i = s.of[k]
                if not len(i): continue
                poly, hh, soft = q[0], q[1], q[2]; x, y = s.flat[i, 0], s.flat[i, 1]; e = s.inside(x, y, poly); w = smooth(0, soft, e); s.rel[i] += hh / K * w; top, foot = (soft * .92, 0.) if hh > 0 else (0., soft * .9); ring = torch.exp(-((e - top) / 1.5) ** 2) * min(1., abs(hh) / 3.); s.edge[i] = torch.maximum(s.edge[i], (ring * .9).to(s.edge.dtype)); s.edge3[i] = torch.maximum(s.edge3[i], (torch.exp(-((e - top) / 4) ** 2) * .8).to(s.edge3.dtype)); f = torch.exp(-((e - foot) / 2.2) ** 2) * min(1., abs(hh) / 3.); s.foot[i] = torch.maximum(s.foot[i], f); s.cav[i] = torch.maximum(s.cav[i], (f * .45).to(s.cav.dtype))
                if hh < 0: s.ao[i] = s.ao[i] * (1 - .35 * w).to(s.ao.dtype)
            for q in lk.get("slots", []):                             # rows of punched slots: dict(box=(x0, y0, x1, y1), pitch=(px, py), size=(w, h), r=radius, shift=every second row moved by this share)
                i = s.of[k]
                if not len(i): continue
                x, y = s.flat[i, 0], s.flat[i, 1]; (x0, y0, x1, y1), (px, py), (w, hh), r = q["box"], q["pitch"], q["size"], q.get("r", min(q["size"]) / 2 - .01); row = torch.floor((y - y0) / py); u = (x - x0) / px + (row % 2) * q.get("shift", 0.); cx, cy = (u - torch.floor(u) - .5) * px, ((y - y0) / py - row - .5) * py; d = torch.hypot((cx.abs() - w / 2 + r).clamp(min=0), (cy.abs() - hh / 2 + r).clamp(min=0)) - r; ok = (x > x0) & (x < x1) & (y > y0) & (y < y1); d = torch.where(ok, d, torch.full_like(d, 99.)); inn = 1 - smooth(-.5, .4, d); s.hole[i] = torch.maximum(s.hole[i], inn); ring = torch.exp(-((d - 1.0) / 1.1) ** 2); s.edge[i] = torch.maximum(s.edge[i], (ring * .8).to(s.edge.dtype)); s.rel[i] -= inn * 2.2 / K; s.cav[i] = torch.maximum(s.cav[i], (inn * .8).to(s.cav.dtype)); s.ao[i] = s.ao[i] * (1 - .85 * inn).to(s.ao.dtype)
        super().paint()

    # ------------------------------------------------------------------ cloth
    def wood(s, mat, i, wrap, f, col, rough, metal, h):
        if mat != "wood_cloth": return super().wood(mat, i, wrap, f, col, rough, metal, h)
        s.F = f
        for k in range(len(s.mat)):
            if s.mat[k] == "wood_cloth" and len(s.of[k]): s.cloth(k, s.of[k], f, col, rough, metal, h)

    def ridge(s, q, cell, seed, stretch=None, octaves=3):
        """Creases: thin raised lines with soft flanks, 0..1."""
        n = fbm(q, cell, octaves, seed, stretch=stretch); return (1 - (n - .5).abs() * 7).clamp(min=0) ** 2

    def cloth(s, k, i, f, col, rough, metal, h):
        dev = s.dev; L = s.look[k]; kind = L.get("kind", "nylon"); C = lambda c: torch.tensor(c, dtype=torch.float32, device=dev)[None]; px = float(s.mm[i].median()) * K; q3 = s.pos[i] * K; x, y, z = s.flat[i].unbind(1); known = bool(s.outl[k]) and float(x.abs().max()) < 9e3; seed = 100 + zlib.crc32((s.part[k] + s.tag[k]).encode()) % 400
        E, E3, X, CV, CV12 = (a[i].float() for a in (s.edge, s.edge3, s.expo, s.cav, s.cav12)); B, M, F, G1, G2, HA, DE, U = (f[n][i].float() for n in ("big", "med", "fine", "g1", "g2", "hair", "deep", "rub")); g = torch.stack([x, y, z * 0], 1) if known else q3; hh = torch.zeros(len(i), device=dev); lift = torch.zeros(len(i), device=dev)
        P = dict(nylon=dict(col=(.030, .031, .033), rough=.72, wrinkle=1.0, worn=.45, fade=.30), canvas=dict(col=(.105, .078, .048), rough=.82, wrinkle=1.5, worn=.75, fade=.40), wax=dict(col=(.070, .047, .026), rough=.56, wrinkle=1.7, worn=.9, fade=.30), leather=dict(col=(.150, .076, .034), rough=.55, wrinkle=.8, worn=.8, fade=.25), webbing=dict(col=(.026, .026, .027), rough=.74, wrinkle=0, worn=.5, fade=.25), jute=dict(col=(.335, .235, .128), rough=.93, wrinkle=.5, worn=.3, fade=.35), knit=dict(col=(.040, .041, .044), rough=.92, wrinkle=.8, worn=.2, fade=.2), foam=dict(col=(.024, .024, .025), rough=.92, wrinkle=0, worn=.2, fade=.1), net=dict(col=(.060, .068, .030), rough=.88, wrinkle=.4, worn=.2, fade=.4), felt=dict(col=(.03, .03, .032), rough=.95, wrinkle=.6, worn=.3, fade=.2))[kind]
        base = C(L.get("col", P["col"])); r0 = L.get("rough", P["rough"]); wr = L.get("wrinkle", P["wrinkle"]); c = base * (1 + .26 * (B - .5) + .18 * (M - .5) + .10 * (F - .5))[:, None] * (1 + f["tone"][i])[:, None]; r = r0 + (B - .5) * .08 + (M - .5) * .06; e, way = s.border(x, y, s.outl[k]) if known else (torch.full_like(x, 60.), y)
        # folds: long soft ones, short creases near the seams
        if wr:
            a = L.get("folds", 0.); st = (2.6, 1, 1) if a == 0 else (1, 2.6, 1); n1 = fbm(g, 46, 3, seed, stretch=st) - .5; cr = s.ridge(g, 30, seed + 1, st, 3) * smooth(.35, .75, fbm(g, 70, 2, seed + 2)); cr2 = s.ridge(g, 12, seed + 3, None, 2) * smooth(.45, .8, fbm(g, 34, 2, seed + 4)); hh = hh + wr * (n1 * 7.0 + cr * 1.5 + cr2 * .55); lift = lift + wr * (.55 * cr + .35 * cr2) + n1 * 1.1; c = c * (1 + .30 * wr * (cr * .6 + cr2 * .4 - .10))[:, None]
        # weave or grain
        if kind in ("nylon", "canvas", "wax"):
            p = max(2.2, 2.6 * px); w = torch.sin(x * 2 * math.pi / p) * torch.sin(y * 2 * math.pi / p); hh = hh + w * .05 + G1 * .035; c = c * (1 + .05 * w + .035 * G1)[:, None]
        elif kind == "webbing":
            p = 3.4; ed = smooth(0, 2.6, e); w = torch.sin(way * 2 * math.pi / p); hh = hh + (w * .16 * ed + torch.exp(-((e - 2.0) / 1.1) ** 2) * .35); c = c * (1 + .16 * w * ed)[:, None]; st = torch.exp(-((e - 4.6) / .7) ** 2) * (torch.sin(way * 2 * math.pi / 5.) > -.3); hh = hh + st * .3
        elif kind == "jute":
            p = L.get("yarn", 5.2); u, v = x / p + (fbm(g, 40, 2, seed + 5) - .5) * 1.4, y / p + (fbm(g, 40, 2, seed + 6) - .5) * 1.4; iu, iv = torch.floor(u), torch.floor(v); fu, fv = u - iu - .5, v - iv - .5; over = ((iu + iv) % 2) > .5; rn = lambda a, b: torch.frac(torch.sin(a * 127.1 + b * 311.7 + seed) * 43758.547).abs(); ya, yb = rn(iu, iu * 0), rn(iv * 1.7, iv * 0 + 3); prof = torch.where(over, torch.sqrt((1 - (fu * 2.0).abs() ** 2).clamp(min=0)) * (.62 + .38 * torch.cos(fv * math.pi)), torch.sqrt((1 - (fv * 2.0).abs() ** 2).clamp(min=0)) * (.62 + .38 * torch.cos(fu * math.pi))); tw = torch.where(over, torch.sin((fv * 3 + fu * 2.2) * 2 * math.pi), torch.sin((fu * 3 + fv * 2.2) * 2 * math.pi)); hh = hh + prof * 1.15 + tw * .10 * prof + G1 * .05
            t = torch.where(over, ya, yb); c = c * (.62 + .55 * prof + .30 * (t - .5) + .06 * tw)[:, None]; c = lerp(c, c * C((1.08, .96, .78)), (t * .5)[:, None]); bite = smooth(.70, .83, fbm(g, 26, 3, seed + 7)); hh = hh - bite * 1.6 + bite * G2 * .5; c = c * (1 - .42 * bite)[:, None]; r = r + .02
        elif kind == "leather":
            cell = 3.4; cu, cv = torch.floor(x / cell), torch.floor(y / cell); d1 = torch.full_like(x, 9.); d2 = torch.full_like(x, 9.)
            for du in (-1, 0, 1):
                for dv in (-1, 0, 1):
                    gx, gy = cu + du, cv + dv; a1 = torch.frac(torch.sin(gx * 127.1 + gy * 311.7) * 43758.547).abs(); a2 = torch.frac(torch.sin(gx * 269.5 + gy * 183.3) * 43758.547).abs(); d = torch.hypot(x / cell - gx - a1, y / cell - gy - a2); d2 = torch.minimum(d2, torch.maximum(d1, d)); d1 = torch.minimum(d1, d)
            gr = smooth(0, .28, d2 - d1); hh = hh + gr * .16 + G1 * .03; c = c * (.86 + .18 * gr)[:, None]; r = r + (1 - gr) * .08
            su = L.get("suede", 0.)
            if su: r = r + su * .28; c = c * (1 + su * .22 * (fbm(g, 9, 3, seed + 8) - .5) * 2)[:, None]
        elif kind == "knit":
            p = 5.; w = torch.cos(x * 2 * math.pi / p); v = torch.sin((y + (x / p - torch.floor(x / p) - .5).abs() * p * .9) * 2 * math.pi / 3.6); hh = hh + w * .40 + v * .16; c = c * (1 + .20 * w + .10 * v)[:, None]
        elif kind == "net":
            p = 7.; u, v = (x + y) / p, (x - y) / p; w = torch.maximum(torch.cos(u * 2 * math.pi), torch.cos(v * 2 * math.pi)); hh = hh + w * .5; c = c * (.72 + .34 * sat(w))[:, None]
        elif kind in ("foam", "felt"): hh = hh + G1 * .10 + G2 * .10; c = c * (1 + .08 * G2)[:, None]
        # camouflage print: list of (color, share, size)
        for n, (cc, share, size) in enumerate(L.get("camo", [])):
            v = fbm(g, size, 3, seed + 20 + n * 3, .45, stretch=L.get("camo_stretch")); v = smooth(1 - share - .02, 1 - share + .02, spread(v, 2.6)); c = lerp(c, C(cc) * (1 + .2 * (M - .5))[:, None], v[:, None])
        # quilting: rows or diamonds, each line a stitched valley
        if L.get("quilt") and known:
            mode, pitch = L["quilt"][:2]; lines = []
            if mode == "rows": lines = [(y, x)]
            elif mode == "cols": lines = [(x, y)]
            elif mode == "grid": lines = [(y, x), (x, y)]
            else: a = .7071; lines = [((x + y) * a, (x - y) * a), ((x - y) * a, (x + y) * a)]
            depth = L["quilt"][2] if len(L["quilt"]) > 2 else pitch * .13; best = torch.full_like(x, 1e9); al = torch.zeros_like(x); inn = smooth(L.get("bind", 0) * .6, L.get("bind", 0) + 6, e)
            for a, b in lines: d = (a / pitch - torch.round(a / pitch)).abs() * pitch; al = torch.where(d < best, b, al); best = torch.minimum(best, d)
            t = sat(best / (pitch * .5)); puff = 1 - (1 - t) ** 2.4; hh = hh + (puff - 1) * depth * inn; pk = (fbm(g, 17, 2, seed + 9, stretch=(1, 3.4, 1) if mode == "rows" else (3.4, 1, 1) if mode == "cols" else None) - .5) * 2.6 * torch.exp(-best / (pitch * .21)); hh = hh + pk * depth * .13 * inn; sti = torch.exp(-(best / .9) ** 2) * inn; on = smooth(-.35, -.1, torch.sin(al * 2 * math.pi / 5.2)); hh = hh - sti * .5 + sti * on * .8; tc = C(L.get("thread", tuple(float(v) * 1.7 + .02 for v in base[0].tolist()))); c = c * (1 - .38 * (1 - t) ** 5 * inn)[:, None]; c = lerp(c, tc, (sti * on * .75)[:, None]); lift = lift + (puff - .6) * .7 * inn; s.rel[i] -= (1 - t) ** 4 * inn * .0; s.foot[i] = torch.maximum(s.foot[i], (1 - t) ** 4 * inn * .7)
        # border: folded tape or hem, then rows of stitches
        if known and kind != "webbing":
            b = L.get("bind", 0.)
            if b: t = 1 - smooth(b - .8, b + .4, e); cb = C(L.get("bind_col", tuple(float(v) * .72 for v in base[0].tolist()))); c = lerp(c, cb * (1 + .2 * (M - .5) + .06 * torch.sin(way * 2 * math.pi / 2.6))[:, None], t[:, None]); hh = hh + t * 1.0 - torch.exp(-((e - b - .6) / 1.1) ** 2) * .7; s.foot[i] = torch.maximum(s.foot[i], torch.exp(-((e - b - .8) / 1.4) ** 2) * .7); r = lerp(r, torch.full_like(r, .70), t * .6)
            for d in L.get("stitch", ()):
                sti = torch.exp(-((e - d) / .85) ** 2); on = smooth(-.35, -.05, torch.sin(way * 2 * math.pi / L.get("stitch_len", 5.2))); hh = hh - torch.exp(-((e - d) / 2.2) ** 2) * .45 + sti * on * .75; tc = C(L.get("thread", tuple(float(v) * 1.8 + .02 for v in base[0].tolist()))); c = lerp(c * (1 - .16 * torch.exp(-((e - d) / 2.4) ** 2))[:, None], tc * (.8 + .4 * F)[:, None], (sti * on * .85)[:, None])
            pk = torch.exp(-(e - max([b, *L.get("stitch", (0,))])).clamp(min=0) / 9); hh = hh + pk * wr * .55 * torch.sin(way * 2 * math.pi / 17 + 9 * fbm(g, 40, 2, seed + 10)) * smooth(0, 6, e) * .55
        for q in L.get("seams", []):                                  # a flat line where two panels are sewn together, felled: [(points), double]
            P2 = np.array(q, np.float32); sg = np.concatenate([P2[:-1], P2[1:]], 1); d = s.seg_dist(x, y, sg); al = x * 0 + (y if abs(P2[-1, 1] - P2[0, 1]) > abs(P2[-1, 0] - P2[0, 0]) else x); hh = hh - torch.exp(-(d / 1.1) ** 2) * 1.0; s.foot[i] = torch.maximum(s.foot[i], torch.exp(-(d / 1.6) ** 2) * .8)
            for o in (4.0, 8.5): sti = torch.exp(-((d - o) / .8) ** 2); on = smooth(-.35, -.05, torch.sin(al * 2 * math.pi / 5.2)); hh = hh + sti * on * .6; c = lerp(c, C(L.get("thread", tuple(float(v) * 1.8 + .02 for v in base[0].tolist()))), (sti * on * .7)[:, None])
        # wear: borders and raised folds go pale and fuzzy, creases keep the dirt
        wn = L.get("worn", P["worn"]); rubd = sat(E3 * .55 * X + E * .35 + sat(lift - .25) * .55 + U * .8) * (.35 + .9 * M); wa = smooth(.30, .80, rubd) * wn; pale = c * 1.55 + .030 if kind != "leather" else c * 1.45 + C((.05, .028, .014)); c = lerp(c, pale, (wa * .75)[:, None]); r = r + wa * (.07 if kind != "wax" else .20) - U * (.10 if kind in ("leather", "wax") else 0); up = sat(s.nrm[i, 2]); c = c * (1 + L.get("fade", P["fade"]) * .5 * (up * (.5 + .8 * B) - .25))[:, None]
        cut = DE * X * (1. if kind in ("leather", "wax", "nylon") else .4); c = lerp(c, c * 1.7 + .03, (cut * .5 + HA * X * .12)[:, None]); hh = hh - cut * .8
        for cc, amount, size in L.get("stains", []):                  # soaked in, not printed: soft borders with a faint dried rim
            v0 = spread(fbm(q3, size * 1.3, 5, seed + 30 + int(size), .58), 1.9) + .30 * (fbm(q3, size * .16, 3, seed + 31 + int(size)) - .5); v = smooth(.88 - amount, 1.32 - amount, v0); rim_ = torch.exp(-((v - .30) / .13) ** 2) * smooth(.5, .8, M); c = lerp(c, C(cc) * (.8 + .4 * M)[:, None], (v * .58)[:, None]); c = c * (1 - .12 * rim_)[:, None]; r = r + v * L.get("stain_rough", .05)
        if L.get("burns"):                                            # sparks of a welder: small black pits with a pale ring
            n = L["burns"]; t = fbm(g, 9, 1, seed + 40); v = smooth(.80, .88, t) * smooth(.4, .7, B); ring = torch.exp(-((t - .77) / .02) ** 2) * smooth(.4, .7, B); c = lerp(c, C((.012, .010, .009)), (v * n)[:, None]); c = c * (1 + .5 * ring * n)[:, None]; hh = hh - v * .9 * n
        col[i] = c; rough[i] = r; metal[i] = L.get("metal", 0.); h[i] = hh / K * L.get("relief", 1.)

    # ------------------------------------------------------------------ own marks, then the dirt of the weapon painter
    def weather(s):
        s.h = s.h + s.rel; f = s.fields; dev = s.dev
        for m in s.spec["marks"]:
            q = getattr(s, "k_" + m["kind"], None)
            if q: q(m)
        soft = torch.tensor([m == "wood_cloth" for m in s.mat], device=dev)[s.sid]
        if soft.any(): keep = s.cav12.clone(); s.cav12 = torch.where(soft, s.cav12 * .45, s.cav12)
        s.col = s.col * (1 - .42 * sat(s.foot))[:, None]; super().weather(); s.occ = s.occ * (1 - .50 * sat(s.foot))
        s.col = lerp(s.col, torch.tensor([[.006, .006, .006]], device=dev), (s.hole * .93)[:, None]); s.rough = lerp(s.rough, torch.full_like(s.rough, .85), s.hole); s.metal = s.metal * (1 - s.hole); s.occ = s.occ * (1 - .8 * s.hole)

    def k_stencil(s, m):
        px = 260; a = stencil(m["text"], px); a = np.pad(a, 40); size = m["size"]; k = px / size; w, hh = a.shape[1] / k, a.shape[0] / k; i, x, y, d = s.hit(m, (w * .5 + size * .3, hh * .5 + size * .3), .30)
        if not len(i): print(f"[paint] stencil {m['text']!r} hits nothing"); return
        f = s.fields; q = s.pos[i]; wob = (fbm(q, 3.2, 2, 61) - .5) * .9; v = s.sample(cv2.GaussianBlur(a, (0, 0), max(.6, k * .22))[None], (x + wob * .5 + w / 2) * k, (hh / 2 - y + wob * .5) * k)[0]; halo = s.sample(cv2.GaussianBlur(a, (0, 0), k * 2.6)[None], (x + w / 2) * k, (hh / 2 - y) * k)[0]; dens = .62 + .55 * spread(fbm(q, 16, 3, 62)); A = sat(smooth(.36, .62, v) * dens * 1.25); over = sat(halo * 1.4) * (1 - A) * smooth(.52, .70, fbm(q, .75, 2, 63)) * .30
        gone = sat(smooth(.52, .72, s.edge[i] * (.5 + .8 * f["med"][i])) + f["deep"][i] * 1.1 + f["hair"][i] * .55 + smooth(.60, .80, f["fine"][i] * .55 + f["med"][i] * .55) * m.get("wear", .55)); A = sat(A + over) * (1 - sat(gone)) * m.get("alpha", 1.); c = torch.tensor(INK[m["fill"]] if isinstance(m["fill"], str) else m["fill"], dtype=torch.float32, device=s.dev)[None]
        s.col[i] = lerp(s.col[i], c * (.80 + .22 * f["med"][i])[:, None], A[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(A, .58), A); s.metal[i] = s.metal[i] * (1 - A); s.h[i] += A * .012

    def k_hits(s, m):
        """Bullets that did not get through: dent, bare ring, flaked paint, lead smear, short cracks."""
        sz = m["size"] if isinstance(m["size"], list) else [m["size"]] * len(m["at"])
        for n, (at, d) in enumerate(zip(m["at"], sz)):
            r0 = d / 2; i, x, y, _ = s.hit(dict(m, at=at), (d * 4, d * 4), .25)
            if not len(i): continue
            f = s.fields; rr = torch.hypot(x, y); th = torch.atan2(y, x); wob = fbm(torch.stack([torch.cos(th) * 3 + n * 9, torch.sin(th) * 3, rr * 0 + n], 1), 1.0, 3, 70 + n) - .5; R = r0 * (1 + .9 * wob); core = 1 - smooth(R * .50, R * .78, rr); flake = 1 - smooth(R * 1.25, R * 1.45, rr * (1 + .25 * (f["fine"][i] - .5))); ring = torch.exp(-((rr - R * .85) / (r0 * .16)) ** 2); smear = torch.exp(-(rr / (r0 * 2.6)) ** 2) * smooth(.45, .7, fbm(torch.stack([th * 2.2 + n * 5, rr * .15, th * 0], 1), .5, 3, 80 + n)); cr = smooth(.93, .985, torch.cos(th * (5 + n % 3) + 3 * wob + n)) * (1 - smooth(r0 * 1.3, r0 * 3.0, rr)) * smooth(r0 * .7, r0 * 1.1, rr)
            C = lambda c: torch.tensor(c, dtype=torch.float32, device=s.dev)[None]; s.col[i] = lerp(s.col[i], C((.30, .295, .28)) * (.7 + .5 * f["fine"][i])[:, None], (flake * .95)[:, None]); s.col[i] = lerp(s.col[i], C((.10, .10, .105)), (smear * .45 * (1 - core))[:, None]); s.col[i] = lerp(s.col[i], C((.018, .017, .016)), (core * .88)[:, None]); s.col[i] = s.col[i] * (1 - .75 * cr)[:, None]; s.metal[i] = lerp(s.metal[i], torch.full_like(rr, .75), flake * (1 - core)); s.rough[i] = lerp(s.rough[i], torch.full_like(rr, .38), flake * .8); s.h[i] = s.h[i] - core * r0 * .55 + ring * r0 * .16 - cr * .10 - flake * .03; s.ao[i] = s.ao[i] * (1 - .55 * core).to(s.ao.dtype)

    def k_scuff(s, m):
        """Long scrapes in a region (w x h around at): where the thing is dragged and dropped."""
        i, x, y, d = s.hit(m, (m["w"] / 2, m["h"] / 2), .25); a = m.get("amount", 1.); f = s.fields
        if not len(i): return
        b = sat(1 - torch.maximum(x.abs() / (m["w"] / 2), y.abs() / (m["h"] / 2))); g = sat(b * 3); t = torch.tensor(math.radians(m.get("angle", 78)), device=s.dev); u, v = x * torch.cos(t) + y * torch.sin(t), -x * torch.sin(t) + y * torch.cos(t); wob = (fbm(s.pos[i], 60, 2, 91) - .5) * 22; q = torch.stack([(v + wob) * 1.0, u / 26, u * 0], 1); n1 = fbm(q, 1.1, 3, 92, .6); n2 = fbm(torch.stack([(v * .8 + u * .35 + wob), (u * .8 - v * .35) / 20, u * 0], 1), .8, 3, 93, .6); on = smooth(.35, .75, fbm(s.pos[i], 24, 3, 94)); k = sat(smooth(.63, .70, n1) + smooth(.66, .72, n2)) * on * g * a; C = torch.tensor(m.get("color", (.20, .198, .19)), dtype=torch.float32, device=s.dev)[None]
        s.col[i] = lerp(s.col[i], C * (.7 + .6 * f["fine"][i])[:, None], (k * .72)[:, None]); s.rough[i] = s.rough[i] + k * .10; s.h[i] -= k * .018; dl = sat(smooth(.55, .85, fbm(s.pos[i], 20, 3, 95)) * g * a); s.rough[i] = lerp(s.rough[i], torch.full_like(k, .66), dl * .5); s.col[i] = s.col[i] * (1 + .35 * dl)[:, None]

    def k_heat(s, m):
        """Heat colors of the weld next to a line of points: straw, purple, blue, then plain; burnt paint on painted parts."""
        P = torch.tensor(m["pts"], dtype=torch.float32, device=s.dev); e = P[1:] - P[:-1]; L2 = (e * e).sum(1).clamp(min=1e-9); o = s.only(m); lo, hi = P.min(0).values - m["w"], P.max(0).values + m["w"]; k = ((s.pos > lo) & (s.pos < hi)).all(1)
        if o is not None: k &= o
        i = torch.nonzero(k)[:, 0]
        if not len(i): return
        d = torch.empty(len(i), device=s.dev)
        for a in range(0, len(i), 100_000): q = s.pos[i[a:a + 100_000]][:, None] - P[None, :-1]; t = ((q * e).sum(2) / L2).clamp(0, 1); d[a:a + 100_000] = (q - e * t[..., None]).norm(dim=2).min(1).values
        w = m["w"]; f = s.fields; d = d * (1 + .5 * (f["med"][i] - .5)); t = d / w; C = lambda c: torch.tensor(c, dtype=torch.float32, device=s.dev)[None]; ok = (t < 1).float(); band = lambda c, b: torch.exp(-((t - c) / b) ** 2) * ok
        s.col[i] = s.col[i] * (1 - .55 * band(.05, .22))[:, None]; painted = 1 - sat(s.metal[i] * 1.6); burn = band(.10, .34) * painted; s.col[i] = lerp(s.col[i], C((.030, .022, .017)), (burn * .85)[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(d, .8), burn * .7); br = band(.55, .20) * painted; s.col[i] = lerp(s.col[i], s.col[i] * C((.62, .46, .30)), (br * .8)[:, None]); bare = 1 - painted
        for cc, p0, b in (((.10, .12, .24), .30, .10), ((.16, .08, .17), .46, .09), ((.34, .22, .09), .64, .12)): s.col[i] = lerp(s.col[i], C(cc) * 1.15, (band(p0, b) * bare * .62)[:, None])

    def k_rust(s, m):
        """Rust running down from a place."""
        i, x, y, d = s.hit(m, (m["w"] / 2, m["h"] / 2), .2)
        if not len(i): return
        f = s.fields; g = sat((1 - (x / (m["w"] / 2)).abs()) * 2) * sat((m["h"] / 2 - y.abs()) / (m["h"] * .25)); n = fbm(torch.stack([x, y / 9, d * 0], 1), 1.6, 3, 97); k = smooth(.50, .70, n + .18 * (f["med"][i] - .5)) * g * m.get("amount", 1.); C = torch.tensor((.150, .055, .020), dtype=torch.float32, device=s.dev)[None]; s.col[i] = lerp(s.col[i], C * (.6 + .8 * f["fine"][i])[:, None], (k * .75)[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(k, .82), k * .8); s.metal[i] = s.metal[i] * (1 - .8 * k)


if __name__ == "__main__":
    import gc
    for turn in range(4):
        cpu = "--cpu" in sys.argv or turn == 3
        try:
            with torch.no_grad(): GearPainter(sys.argv[1], sys.argv[2], cpu).paint()
            break
        except torch.OutOfMemoryError: print("[paint] graphics memory is full, " + ("trying again" if turn < 2 else "painting on the processor"), flush=True)
        gc.collect(); torch.cuda.empty_cache(); time.sleep(8)
