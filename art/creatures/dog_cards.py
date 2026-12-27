"""Attack dog, step 6: fur cards - small strips with painted tufts that break up the outline at neck, breast, cheeks, tail, thighs, elbows, ears and belly - and the texture they use.
  dog_cards.py <work folder>     in: skin.npz   out: cards.npz, art/out/tex/dog_cards_{a,n,orm}.png"""
import os, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog_coat as C, dog_layout as L, dog_rig as R
from texkit import TEX, smooth, srgb, noise
COLS, ROWS = 8, 4                                          # atlas: 8 tufts in each of 4 colors (black, sable, tan, pale)
unit = C.unit


def place(w):
    d = np.load(os.path.join(w, "skin.npz")); v, f, W = d["v"].astype(float), d["f"], d["w"].astype(float); f = f[~d["hide"]]; t = np.concatenate([f[:, [0, 1, 2]], f[f[:, 2] != f[:, 3]][:, [0, 2, 3]]]); rng = np.random.default_rng(12)
    n = np.zeros_like(v); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); [np.add.at(n, t[:, k], fn) for k in range(3)]; n = unit(n); area = np.linalg.norm(fn, axis=1) / 2; c = v[t].mean(1); cn = unit(fn); cw = W[t].mean(1); g = lambda *b: C.group(cw, *b); x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
    q = (c - L.COLLAR_C) @ L.COLLAR_N; vest = L.inside(L.VEST, y, z, .004); fr = smooth(.18, .26, y); dens, size = [], []                                                       # cards per square meter and length of each region
    def region(m, per, ln): dens.append(np.clip(m, 0, 1) * per); size.append(ln)
    region(g("neck", "neck_02", "head") * (q > -.075) * smooth(.022, .006, q - (z - .60) * .10) * (q < .030) * (z > .50), 900, .050)                                  # ruff around the collar
    region(g("neck", "neck_02", "spine_03") * smooth(.20, .26, y) * (cn[:, 1] > .30) * (q < -.045), 1150, .046)                                                         # breast
    region(g("neck", "neck_02", "spine_03", "scapula") * (cn[:, 2] > .15) * (q < -.04) * (y > .125), 800, .040)                                                         # withers
    region(g("head", "jaw") * smooth(.400, .380, y) * (z < .705) * (z > .585) * (x > .035) * (q > .035), 1500, .034)                                                                  # cheeks
    region(g("thigh", "pelvis") * smooth(-.300, -.335, y) * (z > .30) * (cn[:, 1] < -.25), 1700, .046)                                                                  # breeches
    region(g("tail_01", "tail_02", "tail_03", "tail_04", "tail_05"), 1750, .062); region(g("forearm", "upperarm") * (cn[:, 1] < -.50) * smooth(.135, .20, z) * (z < .40), 6500, .030)                      # tail, feathering of the fore legs
    region(g("belly", "spine_01", "spine_02") * (cn[:, 2] < -.55) * (y > -.17) * (y < .06), 520, .034); region(g("pelvis", "spine_01") * (cn[:, 2] > .35) * ~vest * smooth(-.17, -.30, y), 620, .030)      # belly, croup
    region(g("ear") * (cn[:, 1] > .35) * smooth(.815, .775, z) * (np.abs(cn[:, 0]) < .8), 3200, .022)                                                    # inner ear, elbow
    P, N, T, WW, LL = [], [], [], [], []
    for m, ln in zip(dens, size):
        k = m * area; cnt = rng.poisson(k) if k.sum() < 1 else np.bincount(rng.choice(len(k), int(round(k.sum())), p=k / k.sum()), minlength=len(k)); i = np.repeat(np.arange(len(k)), cnt)
        if not len(i): continue
        a, b = rng.random(len(i)), rng.random(len(i)); s = a + b > 1; a[s], b[s] = 1 - a[s], 1 - b[s]; B_ = np.stack([1 - a - b, a, b], 1)[..., None]; P.append((v[t[i]] * B_).sum(1)); N.append(unit((n[t[i]] * B_).sum(1))); WW.append((W[t[i]] * B_).sum(1)); LL.append(ln * rng.uniform(.75, 1.25, len(i)))
    P, N, W_, LL = np.concatenate(P), np.concatenate(N), np.concatenate(WW), np.concatenate(LL); keep = ~L.hidden(P) & ~((np.abs((P - L.COLLAR_C) @ L.COLLAR_N) < .013)); P, N, W_, LL = P[keep], N[keep], W_[keep], LL[keep]; T = C.flow(P, N, W_, .16); neck = C.group(W_, "neck", "neck_02", "head", "jaw"); low = np.clip(C.group(W_, "pelvis", "spine_01", "spine_03", "scapula", "thigh"), 0, 1); dark, pale, _ = C.pattern(P, N, W_); u = rng.random(len(P))
    row = np.where(dark > .35 + .5 * u, 0, np.where(dark > .10 + .35 * u, 1, np.where(pale > .25 + .5 * u, 3, 2))); tail = C.group(W_, "tail_01", "tail_02", "tail_03", "tail_04", "tail_05") > .4; under = tail & (N[:, 1] > 0); LL[under] *= 1.25
    tp = tail * smooth(.255, .185, P[:, 2]); end = tail * smooth(.25, .85, N @ np.array([0, -.397, -.918])); LL = LL * (1 - .30 * tp)                                          # the tail runs out in a point: shorter, narrower, flatter tufts, and those on its end point backwards
    k = len(P); wd = LL * (rng.uniform(.44, .62, k) + .14 * tail); a0 = np.radians(rng.uniform(13, 27, k) * (1 - .45 * low) * (1 - .30 * neck) + 5 * tail); a1 = a0 - np.radians(rng.uniform(6, 20, k) * (1 - .4 * low)); wd = wd * (1 - .42 * tp); a0 = a0 * (1 - .65 * tp) * (1 - end) + np.radians(72) * end; a1 = a1 * (1 - .9 * tp) * (1 - end) + np.radians(80) * end; tw = np.radians(rng.normal(0, 17, k)); S_ = np.cross(N, T); S_ = S_ * np.cos(tw)[:, None] + N * np.sin(tw)[:, None]
    d1 = T * np.cos(a0)[:, None] + N * np.sin(a0)[:, None]; d2 = T * np.cos(a1)[:, None] + N * np.sin(a1)[:, None] + np.array([0, 0, -.10]); d2 = unit(d2); r0 = P - N * .0012 - T * .004; r1 = r0 + d1 * (LL * .5)[:, None]; r2 = r1 + d2 * (LL * .5)[:, None]; h = wd[:, None] / 2; V = np.stack([r0 - S_ * h * .85, r0 + S_ * h * .85, r1 - S_ * h, r1 + S_ * h, r2 - S_ * h * .9, r2 + S_ * h * .9], 1)
    nn = np.stack([unit(N - S_ * .30), unit(N + S_ * .30)] * 3, 1); col = rng.integers(0, COLS, k); flip = rng.random(k) < .5; e = .006; u0, u1 = (col + e * COLS) / COLS, (col + 1 - e * COLS) / COLS; u0, u1 = np.where(flip, u1, u0), np.where(flip, u0, u1); v0, v1 = 1 - (row + 1) / ROWS + .004, 1 - row / ROWS - .004; vm = (v0 + v1) / 2; UV = np.stack([np.stack([u0, v0], 1), np.stack([u1, v0], 1), np.stack([u0, vm], 1), np.stack([u1, vm], 1), np.stack([u0, v1], 1), np.stack([u1, v1], 1)], 1)
    base = np.arange(k)[:, None] * 6; F = np.concatenate([base + [1, 0, 2, 3], base + [3, 2, 4, 5]]); np.savez(os.path.join(w, "cards.npz"), v=V.reshape(-1, 3), n=nn.reshape(-1, 3), f=F, uv=UV.reshape(-1, 2), w=np.repeat(W_, 6, 0).astype(np.float32)); print("[cards]", k, "cards", 4 * k, "tris; per color", np.bincount(row, minlength=4).tolist())


def paint(res=1024, ss_=3, seed=5):
    """Tufts of wet hair: strands start side by side and run together into a few points."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter, distance_transform_edt
    rng = np.random.default_rng(seed); cw, ch = res // COLS, res // ROWS; A = np.zeros((res, res, 3)); AL = np.zeros((res, res)); H = np.zeros((res, res)); RO = np.full((res, res), .5); pal = [((C.BLACK * 1.2, C.SOOT * .8), (C.SOOT * 1.1, C.SOOT * 1.6), .16), ((C.BLACK * 1.3, C.BLACK * 1.5), (C.TAN * .55, C.TAN * .85), .34), ((C.TAN * .70, C.TAN * 1.15), (C.BLACK * 1.4, C.SOOT * 1.2), .10), ((C.PALE * .66, C.PALE * 1.02), (C.TAN * .70, C.TAN * 1.05), .22)]      # root and tip of most strands, of the others, and how many others
    for r in range(ROWS):
        for c in range(COLS):
            W, Hh = cw * ss_, ch * ss_; col = Image.new("RGB", (W, Hh)); al = Image.new("L", (W, Hh)); hi = Image.new("L", (W, Hh)); dc, da, dh = ImageDraw.Draw(col), ImageDraw.Draw(al), ImageDraw.Draw(hi); k = rng.integers(4, 7); tips = np.sort(rng.uniform(.16, .84, k)); tl = rng.uniform(.70, .97, k); tl[rng.integers(k)] = .97; n = 92; main, other, share = pal[r]; order = rng.permutation(n)
            for m, i in enumerate(order):
                x0 = .10 + .80 * (i + rng.random()) / n; g = int(np.argmin(np.abs(tips - x0 + rng.normal(0, .05)))); stray = rng.random() < .10; ln = tl[g] * rng.uniform(.72, 1.0) * (rng.uniform(.75, 1.02) if stray else 1); x1 = tips[g] + rng.normal(0, .022) + (rng.normal(0, .10) if stray else 0); s = np.linspace(0, 1, 15); bow = rng.normal(0, .035); X = x0 + (x1 - x0) * s ** 1.35 + bow * np.sin(np.pi * s); X = np.clip(X, .03, .97); Y = s * ln * .985; wd = rng.uniform(1.0, 1.7) * ss_ * (1 - .72 * s ** 2.2); br = rng.uniform(.52, 1.32); hv = .35 + .65 * m / n; root, tip = other if rng.random() < share else main; mx = rng.uniform(.3, 1)
                for j in range(14):
                    p = [(X[j] * W, Hh - 1 - Y[j] * Hh), (X[j + 1] * W, Hh - 1 - Y[j + 1] * Hh)]; q = s[j]; cc = srgb((root * (1 - q * mx) + tip * q * mx) * br * (.72 + .36 * q)); w_ = max(1, int(round(wd[j]))); dc.line(p, tuple(int(255 * x) for x in cc), w_); da.line(p, 255, w_); dh.line(p, int(255 * hv * (.35 + .65 * np.sin(np.pi * (.12 + .8 * q)))), w_)
            f = lambda im: np.asarray(im, np.float32).reshape(ch, ss_, cw, ss_, -1).mean((1, 3)) / 255; a = f(al)[..., 0]; cov = np.maximum(a, 1e-3)[..., None]; sl = (slice(r * ch, (r + 1) * ch), slice(c * cw, (c + 1) * cw)); A[sl] = f(col) / cov * (a[..., None] > .02); y = np.linspace(1, 0, ch)[:, None]; AL[sl] = np.clip(a * 1.35, 0, 1) * smooth(-.01, .07, y); H[sl] = f(hi)[..., 0] / cov[..., 0]; RO[sl] = .52 - .08 * y
    idx = distance_transform_edt(AL < .35, return_distances=False, return_indices=True); A = A[idx[0], idx[1]]; H = H[idx[0], idx[1]]; H = gaussian_filter(H, .7); gy, gx = np.gradient(H); nrm = np.stack([-gx * 2.8, gy * .8, np.ones_like(H)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True); y = np.tile(np.linspace(1, 0, ch)[:, None], (ROWS, res)); ao = .70 + .30 * smooth(0, .4, y)
    sv = lambda a, s, m="RGB": Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(TEX, f"dog_cards_{s}.png"), compress_level=6); sv(np.dstack([A, AL]), "a"); sv(nrm * .5 + .5, "n"); sv(np.dstack([ao, RO, 0 * ao]), "orm"); print("[cards] atlas", res, "covered %.0f%%" % (100 * (AL > .5).mean()))


if __name__ == "__main__": place(sys.argv[1]); paint()
