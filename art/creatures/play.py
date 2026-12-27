"""Plays the EXPORTED files (data/mesh/*.bfm + data/anim/*.bfa) on the CPU and draws contact sheets, so what you see is what the game gets.
  play.py <mesh> <skeleton> <clip|clip@t0-t1> <out.png> [n=10] [cols=5] [view=side|front|34|34b|back|top] [span=1.5] [tex=0|1] [lod=0] [w=420] [h=320] [gun=wpn_x]
Side view looks at the right side: the dog runs to the left... mirrored so that it runs to the right."""
import json, os, struct, sys
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_lib as al
from quicklook import look, normals
from numba import njit
from bf_read import read_bfm, skinned, materials, skeleton
ROOT = al.ROOT


@njit(fastmath=True)
def _tex(P, N, U, T, Mi, TX, TS, cut, W, H, img, zb):
    L1 = np.array([-.45, .60, .66]); L1 /= np.sqrt((L1**2).sum()); L2 = np.array([.85, .15, .35]); L2 /= np.sqrt((L2**2).sum())
    for i in range(len(T)):
        a, b, c = T[i, 0], T[i, 1], T[i, 2]; x0, y0, x1, y1, x2, y2 = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-12: continue
        k = Mi[i]; tw = TS[k, 0]; th = TS[k, 1]
        for y in range(max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, H - 1) + 1):
            for x in range(max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, W - 1) + 1):
                px, py = x + .5, y + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / ar; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / ar; w0 = 1 - w1 - w2
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6: continue
                z = w0 * P[a, 2] + w1 * P[b, 2] + w2 * P[c, 2]
                if z <= zb[y, x]: continue
                u = w0 * U[a, 0] + w1 * U[b, 0] + w2 * U[c, 0]; v = w0 * U[a, 1] + w1 * U[b, 1] + w2 * U[c, 1]; tx = int((u - np.floor(u)) * tw) % tw; ty = int((v - np.floor(v)) * th) % th
                if cut[k] and TX[k, ty, tx, 3] < .5: continue
                zb[y, x] = z; nx = w0 * N[a, 0] + w1 * N[b, 0] + w2 * N[c, 0]; ny = w0 * N[a, 1] + w1 * N[b, 1] + w2 * N[c, 1]; nz = w0 * N[a, 2] + w1 * N[b, 2] + w2 * N[c, 2]; l = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9; nx /= l; ny /= l; nz /= l
                if nz < 0 and cut[k]: nx, ny, nz = -nx, -ny, -nz
                d = .28 + .22 * (.5 + .5 * ny) + .85 * max(nx * L1[0] + ny * L1[1] + nz * L1[2], 0.0) + .25 * max(nx * L2[0] + ny * L2[1] + nz * L2[2], 0.0)
                for q in range(3): img[y, x, q] = TX[k, ty, tx, q] * d


_texcache = {}
def tex_arrays(mats, res=1024):
    """Albedo (linear) of every material as one array stack; flat tint when there is no image."""
    from PIL import Image
    defs = materials(); out = np.ones((len(mats), res, res, 4), np.float32); ts = np.zeros((len(mats), 2), np.int64); cut = np.zeros(len(mats), np.bool_)
    for i, m in enumerate(mats):
        d = defs.get(m, {}); t = np.array(d.get("tint", [1, 1, 1]), float); ts[i] = res, res; cut[i] = d.get("mode") in ("mask",); p = d.get("albedo", ""); p = os.path.join(ROOT, "art", "out", "tex", p.replace("tex/", "", 1) + ".png")
        if d.get("albedo") and os.path.exists(p):
            im = np.asarray(Image.open(p).convert("RGBA").resize((res, res), Image.BILINEAR), np.float32) / 255; out[i, ..., :3] = im[..., :3] ** 2.2 * t; out[i, ..., 3] = im[..., 3]
        else: out[i, ..., :3] = t
        if d.get("emissive_scale"):
            q = os.path.join(ROOT, "art", "out", "tex", d["emissive"].replace("tex/", "", 1) + ".png") if d.get("emissive") else ""; e = np.asarray(Image.open(q).convert("RGB").resize((res, res), Image.BILINEAR), np.float32) / 255 if q and os.path.exists(q) else np.ones(3, np.float32); out[i, ..., :3] += e ** 2.2 * np.array(d.get("emissive_color", [1, 1, 1]), np.float32) * 1.4
    return out, ts, cut


def draw(items, view, size, center, span, tex=False, ss=2, bg=.86, mir=False):
    """items: [(mesh dict, v, n)]"""
    V, N, U, T, M, mats, base = [], [], [], [], [], [], 0
    for ms, v, n in items: V.append(v); N.append(n); U.append(ms["uv"]); T.append(ms["t"] + base); M.append(ms["m"] + len(mats)); mats += ms["mats"]; base += len(v)
    V, N, U, T, M = map(np.concatenate, (V, N, U, T, M)); W, H = size[0] * ss, size[1] * ss; az, el = view; a, e = np.radians(az), np.radians(el); fwd = -np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); right = np.cross(fwd, (0, 0, 1.0)) if abs(el) < 89 else np.array([1.0, 0, 0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    q = V - np.asarray(center, float); s = W / span; P = np.stack([q @ right * s + W / 2, -(q @ up) * s + H / 2, -(q @ fwd)], 1); Q = np.stack([N @ right, N @ up, -(N @ fwd)], 1); img = np.full((H, W, 3), bg); zb = np.full((H, W), -1e9)
    fz = -(np.array([0, 0, 0.0]) - np.asarray(center, float)) @ up * s + H / 2
    if abs(el) < 20: img[int(np.clip(fz, 0, H - 1)):, :, :] = bg * .72
    if tex: tx, ts, cut = _texcache.setdefault(tuple(mats), tex_arrays(mats)); _tex(P, Q, U, T, M.astype(np.int64), tx, ts, cut, W, H, img, zb); img = np.where(zb[..., None] > -1e8, np.clip(img, 0, 1) ** (1 / 2.2), img)
    else:
        from quicklook import _raster
        _raster(P, Q, np.full((len(V), 3), .62), T.astype(np.int64), W, H, img, zb)
    img = img.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3)); return img[:, ::-1] if mir else img


VIEWS = {"side": (-90, 3), "right": (90, 3), "front": (0, 5), "34": (35, 10), "34b": (145, 12), "back": (180, 8), "top": (0, 89.9), "low34": (28, -2)}
def main():
    from PIL import Image, ImageDraw
    mesh, skel, cl, out = sys.argv[1:5]; o = dict(a.split("=") for a in sys.argv[5:]); n, cols, span = int(o.get("n", 10)), int(o.get("cols", 5)), float(o.get("span", 1.5)); size = (int(o.get("w", 420)), int(o.get("h", 320))); ms = read_bfm(mesh, int(o.get("lod", 0))); names, par, inv = skeleton(skel); A = al.read_bfa(skel); rng = None
    if "@" in cl: cl, r = cl.split("@"); rng = [float(x) for x in r.split("-")]
    c = A[cl]; k = len(c["world"]) - 1; dur = k / c["fps"]; t0, t1 = rng or (0, dur); ts = [t0 + (t1 - t0) * i / (n if c["loop"] and not rng else max(1, n - 1)) for i in range(n)]; o.setdefault("view", "side"); view = VIEWS[o["view"]] if o["view"] in VIEWS else tuple(float(x) for x in o["view"].split(",")); ctr = tuple(float(x) for x in o["ctr"].split(",")) if "ctr" in o else (0, .02, .43); rows = -(-n // cols); big = np.ones((rows * size[1], cols * size[0], 3))
    base = al.read_bfa(skel)["idle"]["world"][0] if c["additive"] else None
    for i, t in enumerate(ts):
        f = c["world"][min(k, int(round(t * c["fps"])))]
        if base is not None: w = {}; L = {b: np.linalg.inv(base[names[p]]) @ base[b] if p >= 0 else base[b] for b, p in zip(names, par)}; [w.__setitem__(b, (w[names[p]] if p >= 0 else np.eye(4)) @ np.block([[L[b][:3, :3] @ f[b][:3, :3], (L[b][:3, 3] + f[b][:3, 3])[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])) for b, p in zip(names, par)]; f = w
        v, nn = skinned(ms, names, inv, f); im = draw([(ms, v, nn)], view, size, ctr, span, o.get("tex") == "1"); r, q = divmod(i, cols); big[r * size[1]:(r + 1) * size[1], q * size[0]:(q + 1) * size[0]] = im
    im = Image.fromarray((np.clip(big, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for i, t in enumerate(ts): r, q = divmod(i, cols); d.text((q * size[0] + 6, r * size[1] + 4), f"{cl} {t:.2f}s", fill=(20, 20, 20), font_size=15)
    im.save(out); print(out, im.size)
if __name__ == "__main__": main()
