"""Contact sheets of finished materials without a 3D program.  swatch.py out.png [cell px] name name ...
Per material: whole tile (albedo) | close-up at 1:1 lit from a low lamp | 4 x 4 repeat lit the same way | normal, roughness, occlusion, metal as quarter pictures."""
import sys, json
from texlib import *
from PIL import ImageDraw, ImageFont
from materials import M, ATLAS
FONT = lambda s: ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Bold.ttf", s)
def load(n):
    r = lambda s: np.asarray(Image.open(os.path.join(TEX, f"{n}_{s}.png")), np.float32) / 255 if os.path.exists(os.path.join(TEX, f"{n}_{s}.png")) else None
    a, nr, o = r("a"), r("n"), r("orm"); al = a[..., 3] if a is not None and a.shape[2] == 4 else None; a = lin(a[..., :3]); h, w = a.shape[:2]
    nr = np.dstack([np.zeros((h, w)), np.zeros((h, w)), np.ones((h, w))]).astype(np.float32) if nr is None else nr[..., :3] * 2 - 1; o = np.dstack([np.ones((h, w)), np.full((h, w), .5), np.zeros((h, w))]).astype(np.float32) if o is None else o[..., :3]; return a, nr, o, al
def lit(a, n, o, size_m, normal_scale=1.0, lamps=None, amb=(.055, .062, .075), eye=(0, .25, .9)):
    """Top view of a flat sample size_m wide, camera above, small lamps close to the surface; GGX."""
    h, w = a.shape[:2]; y, x = np.meshgrid((.5 - (np.arange(h) + .5) / h) * size_m * h / w, ((np.arange(w) + .5) / w - .5) * size_m, indexing="ij"); P = np.stack([x, y, np.zeros_like(x)], -1).astype(np.float32); n = n.copy(); n[..., :2] *= normal_scale; n /= np.linalg.norm(n, axis=-1, keepdims=True)
    V = np.array(eye, np.float32) * size_m * 1.4 - P; V /= np.linalg.norm(V, axis=-1, keepdims=True); met = o[..., 2:3]; F0 = .04 * (1 - met) + a * met; dif = a * (1 - met); al2 = np.maximum(o[..., 1], .045) ** 2; out = (dif * C3(amb) + F0 * C3(amb) * 1.6) * o[..., :1]; nv = np.maximum((n * V).sum(-1), 1e-3)
    for lp, lc in (lamps or [((-.62, .55, .26), (2.6, 2.25, 1.8)), ((.75, -.35, .35), (.55, .75, 1.1))]):
        L = np.array(lp, np.float32) * size_m - P; d2 = (L ** 2).sum(-1, keepdims=True) / size_m ** 2; L /= np.linalg.norm(L, axis=-1, keepdims=True); H = L + V; H /= np.linalg.norm(H, axis=-1, keepdims=True); nl = np.maximum((n * L).sum(-1), 0); nh = np.maximum((n * H).sum(-1), 0); vh = np.maximum((V * H).sum(-1), 0); a2 = np.maximum(al2 ** 2, 4e-4)
        D = a2 / (math.pi * ((nh ** 2) * (a2 - 1) + 1) ** 2); G = .5 / np.maximum(nl * np.sqrt(nv ** 2 * (1 - a2) + a2) + nv * np.sqrt(nl ** 2 * (1 - a2) + a2), 1e-4); F = F0 + (1 - F0) * ((1 - vh) ** 5)[..., None]; out = out + (dif / math.pi * (1 - F) + F * (D * G)[..., None]) * nl[..., None] * np.array(lc, np.float32) / d2 * (.5 + .5 * o[..., :1])
    return out
def C3(c): return np.array(c, np.float32)
def view(x, k=1.0): x = np.maximum(x * k, 0); x = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14); return (srgb(x) * 255 + .5).astype(np.uint8)
def row(name, s):
    a, n, o, al = load(ATLAS.get(name, name)); unit, tile, ex = M[name][4], M[name][5], M[name][6]; ns = ex.get("normal_scale", 1)
    if al is not None and ex.get("mode") in ("blend", "glass", "mask"): y, x = np.indices(al.shape); ck = np.where(((x // 64) + (y // 64)) % 2 == 0, .05, .16)[..., None].astype(np.float32); a = mix(ck, a, al)
    h, w = a.shape[:2]; c = min(s, h, w); cut = lambda q: q[h // 3:h // 3 + c, w // 3:w // 3 + c] if h // 3 + c <= h else q[:c, :c]; big = lambda q: cv2.resize(q, (s, s), interpolation=cv2.INTER_CUBIC) if q.shape[0] != s else q
    k = .30 / max(float(lum(a).mean()), .02); k = min(max(k ** .55, .7), 3.2); sm = lambda q, m: cv2.resize(q, (m, m), interpolation=cv2.INTER_AREA); four = lambda q: np.tile(sm(q, s // 4), (4, 4, 1)); fs = four(n)
    p = [(srgb(sm(a, s)) * 255 + .5).astype(np.uint8), big(view(lit(cut(a), cut(n), cut(o), 1, ns), k * 1.5)), view(lit(four(a), fs, four(o), 1, ns), k * 1.5)]
    q = np.zeros((s, s, 3), np.uint8); hs = s // 2; q[:hs, :hs] = (sm(n, hs) * .5 + .5) * 255; q[:hs, hs:hs * 2] = sm(o[..., 1:2].repeat(3, 2), hs) * 255; q[hs:hs * 2, :hs] = sm(o[..., :1].repeat(3, 2), hs) * 255; q[hs:hs * 2, hs:hs * 2] = sm(o[..., 2:3].repeat(3, 2), hs) * 255; return np.hstack(p + [q])
if __name__ == "__main__":
    out, s = sys.argv[1], int(sys.argv[2]) // 4 * 4; names = sys.argv[3:]; cols = 2 if len(names) > 3 else 1; R = [row(n, s) for n in names]; rows = (len(R) + cols - 1) // cols; lab = 26; im = Image.new("RGB", (cols * s * 4 + (cols - 1) * 12, rows * (s + lab)), (16, 17, 18)); d = ImageDraw.Draw(im)
    for i, r in enumerate(R): x, y = (i % cols) * (s * 4 + 12), (i // cols) * (s + lab); im.paste(Image.fromarray(r), (x, y + lab)); a = M[names[i]]; d.text((x + 6, y + 2), f"{names[i]}   tile {a[5]} m   seam {noseam(np.asarray(Image.open(os.path.join(TEX, ATLAS.get(names[i], names[i]) + '_a.png')).convert('L'))):.2f}", font=FONT(17), fill=(235, 230, 220))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); im.save(out); print(out, im.size)
