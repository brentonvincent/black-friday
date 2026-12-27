"""Bare skin of the players who wear no balaclava (Night Manager, Camper): forehead, temples and short hair in the same tone as the base face.
paint(P): colour, roughness, relief by position; used by the temple piece on the gear sheet and by this file for the face.
Run this file: it takes the face out of the base sheet (art/out/tex/chr_gear_*), gives real skin to everything that lies under the balaclava there, and writes art/out/tex/gp_face_a/_n/_orm.png (the upper left 1024 x 512 of that sheet)."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + "/../../.."); BASE = HERE + "/../base_src/"
sys.path[:0] = [HERE, HERE + "/.."]
TONE = np.array((.400, .252, .169), np.float32); HAIR = np.array((.020, .0135, .0100), np.float32); EYE_Z = 1.684
clip01 = lambda x: np.clip(x, 0, 1)
sm = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))


def paint(P):
    from bake import noise
    P = np.asarray(P, np.float64); n = lambda s, seed, o=3: noise(P, s, seed, o); a = np.degrees(np.arctan2(P[..., 0], P[..., 1] + .014)); b = np.abs(a); z = P[..., 2]
    col = TONE * (1 + .070 * n(.013, 301, 4) + .040 * n(.0024, 302))[..., None]; red = (.06 * n(.017, 303))[..., None]; col = col * (1 + red * np.array((.5, -.9, -1.)))
    rough = .50 + .05 * n(.004, 304); h = .00005 * n(.0010, 305, 2)
    for z0, d, w in ((1.7078, .00026, .0011), (1.7142, .00034, .0012), (1.7212, .00030, .0013), (1.7290, .00020, .0013)):               # creases of the forehead
        c = np.exp(-((z - z0 - .0011 * n(.030, 306, 2) - .0016 * np.cos(np.radians(a * 2.4))) / w) ** 2) * sm((52 - b) / 22) * clip01(.75 + .5 * n(.018, 307, 2)); h = h - d * c; col = col * (1 - .15 * c)[..., None]
    j = .006 * n(.008, 308, 3); line = np.where(b < 74, np.interp(b, [40, 52, 62, 70, 74], [1.752, 1.741, 1.729, 1.672, 1.650]), np.interp(b, [74, 84, 100, 116, 180], [1.700, 1.706, 1.664, 1.606, 1.596])); k = sm((z - line + j) / .009); st = noise(P * (1., 1., .16), .0011, 377, 2)
    t = clip01(k * 1.30 + st * .40 * (k > .02) * (1 - k * .5)); stub = (sm((z - line + .011 + j) / .013) * (1 - k) * .38 * clip01(.6 + 1.4 * n(.0010, 309, 1))); col = col * (1 - stub)[..., None] + HAIR * 2.5 * stub[..., None]; col = col * (1 - t)[..., None] + HAIR * (1 + .55 * st)[..., None] * t[..., None]; rough = rough * (1 - t) + .62 * t; h = h + .0005 * k * st
    return col.clip(0, 1).astype(np.float32), rough.astype(np.float32), h.astype(np.float32), t.astype(np.float32)


# ------------------------------------------------ the edge of the base face
def rim():
    """Outer edge of the base person's face as one ordered ring of point numbers, and all its points."""
    z = np.load(BASE + "frames.npz"); V, F = z["face_V"].astype(float), z["face_F"]; key = np.unique(np.round(V, 5), axis=0, return_inverse=True)[1].reshape(-1); first = {}; [first.setdefault(k, i) for i, k in enumerate(key)]; rep = np.array([first[k] for k in key]); E = {}
    for t in F:
        for i in range(3): p, q = rep[t[i]], rep[t[(i + 1) % 3]]; E[(p, q)] = 1
    nxt = {p: q for p, q in E if (q, p) not in E}; best = []
    while nxt:
        s = next(iter(nxt)); loop = [s]; q = nxt.pop(s)
        while q != s and q in nxt: loop.append(q); q = nxt.pop(q)
        best = loop if len(loop) > len(best) else best
    return V, np.array(best), rep


def face_points(hd):
    """The base face for a bare head: where its edge was pressed under the balaclava it goes back to the level of the forehead. Returns all points, the ring, and for the ring angle, height and how far it stands above the bare head."""
    import heads as HD
    from scipy.ndimage import gaussian_filter1d
    V, r, rep = rim(); f = hd.smooth(.0045); q = V[r]; a = np.degrees(np.arctan2(q[:, 0], q[:, 1] + .014)); R = np.hypot(q[:, 0], q[:, 1] + .014); H = HD.ring(f, a, q[:, 2]); d = R - np.hypot(H[:, 0], H[:, 1] + .014); top = q[:, 2] > 1.6980; g = d.copy()
    bad = top & (d < 0); x = np.arange(len(r)); g[bad] = np.interp(x[bad], x[~bad], d[~bad]); s = gaussian_filter1d(np.where(top, g, d), 2., mode="wrap"); g = np.where(top, np.clip(s, .0012, .0030), d); q2 = HD.AX + HD.dirs(a) * (np.hypot(H[:, 0], H[:, 1] + .014) + g)[:, None]; q2[:, 2] = q[:, 2]; W = V.copy(); W[r] = q2
    return W[rep], r, a, q[:, 2], g


# ------------------------------------------------ the face sheet
def lin(x): x = np.asarray(x, np.float32) / 255; return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def srgb(x): x = np.clip(x, 0, 1); return np.round(np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055) * 255).astype(np.uint8)


def sheet(w=1024, h=512, N=2048):
    import cv2
    from PIL import Image
    from scipy.ndimage import distance_transform_edt as edt
    G = lambda x, s: cv2.GaussianBlur(x, (0, 0), s); T = ROOT + "/art/out/tex/"; z = np.load(BASE + "frames.npz"); F, uv = z["face_F"], z["face_uv"].astype(float); import gear; V = face_points(gear.HEAD())[0]
    A, NM, O = (np.asarray(Image.open(f"{T}chr_gear_{k}.png").convert("RGB"))[:h, :w] for k in ("a", "n", "orm")); col = lin(A); pos = np.full((h, w, 3), np.nan, np.float32)
    for f, q in zip(F, uv):
        p = np.c_[q[:, 0] * N, (1 - q[:, 1]) * N] - .5; x0, y0 = np.floor(p.min(0)).astype(int) - 1; x1, y1 = np.ceil(p.max(0)).astype(int) + 2; X, Y = np.meshgrid(np.arange(max(x0, 0), min(x1, w)), np.arange(max(y0, 0), min(y1, h))); d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1]); b = ((X - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (Y - p[0, 1])) / d; c = ((p[1, 0] - p[0, 0]) * (Y - p[0, 1]) - (X - p[0, 0]) * (p[1, 1] - p[0, 1])) / d; o = (b >= -.02) & (c >= -.02) & (b + c <= 1.02); pos[Y[o], X[o]] = (V[f[0]] * (1 - b - c)[..., None] + V[f[1]] * b[..., None] + V[f[2]] * c[..., None])[o]
    face = np.isfinite(pos[..., 0]); i = edt(~face, return_distances=False, return_indices=True); pos = pos[i[0], i[1]]                                      # beyond the edge the nearest point goes on
    # where the base sheet really shows the portrait (see photo() in base_color.py), without its soft outer 2 mm
    px, py = 606 - pos[..., 0] * 1000 / .1005, 309 - (pos[..., 2] - EYE_Z) * 1000 / .1005; hat = np.zeros((832, 1216), np.uint8); cv2.fillPoly(hat, [np.array([(0, 0), (1215, 0), (1215, 330), (1196, 250), (1160, 175), (1100, 118), (1010, 82), (900, 62), (608, 44), (400, 62), (250, 86), (140, 118), (70, 168), (30, 260), (14, 400), (0, 420)])], 1); hat[:, :26] = 1; hat[:, 1190:] = 1; hat[790:] = 1
    ins = (px >= 0) & (px < 1216) & (py >= 0) & (py < 832); real = np.zeros((h, w), bool); real[ins] = hat[py[ins].astype(int), px[ins].astype(int)] == 0; real[(~face)] = False
    eyes = cv2.dilate((~cv2.morphologyEx(face.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool)).astype(np.uint8), np.ones((3, 3))) * 0; inner = edt(real | (~face & (np.abs(pos[..., 0]) < .058) & (np.abs(pos[..., 2] - EYE_Z) < .012))); wr = sm((inner - 9) / 16.)
    own, rough, hgt, hair = paint(pos); L = np.array((.3, .59, .11), np.float32); lum = col @ L
    src = ((inner > 14) & (lum > .150)).astype(np.float32) + 1e-5; lo = lambda s: G(col * src[..., None], s) / G(src, s)[..., None]; near = lo(9.); wide = lo(34.); ratio = np.clip((.35 * near + .65 * wide) / TONE, .82, 1.25); dist = edt(~(inner > 14)); fade = np.exp(-(dist / 58.) ** 1.4)[..., None]; own = own * (1 + (ratio - 1) * fade * (1 - hair)[..., None])
    # pores and fine lines: noise with the spectrum of the portrait's own cheek and nose, the same in every direction
    lg = np.log(np.maximum(lum, 1e-3)); lg = lg - G(lg, 5); f_ = np.hypot(np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]); k = np.linspace(0, .72, 61); amp = np.zeros(61); std = []
    for cy, cx in ((318, 150), (318, 560), (300, 380)): c = lg[cy:cy + 80, cx:cx + 80]; std.append(c.std()); c = np.abs(np.fft.fft2((c - c.mean()) * np.outer(np.hanning(80), np.hanning(80)))) ** 2; q = np.hypot(np.fft.fftfreq(80)[:, None], np.fft.fftfreq(80)[None]); j = np.digitize(q.reshape(-1), k) - 1; amp += np.bincount(j, c.reshape(-1), 61) / np.maximum(np.bincount(j, minlength=61), 1)
    g = np.fft.ifft2(np.fft.fft2(np.random.RandomState(11).randn(h, w)) * np.interp(f_, k, np.sqrt(np.convolve(amp, np.ones(3) / 3, "same")))).real; g = (g / g.std() * np.mean(std) * .60).astype(np.float32); own = own * np.exp(g * (1 - .7 * hair))[..., None]; hgt = hgt + g * .00016
    out = own * (1 - wr)[..., None] + col * wr[..., None]
    m = .132 / 832.; gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) / (2 * m); gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) / (2 * m); n = np.stack([-gx, gy, np.ones_like(hgt)], -1); n0 = NM.astype(np.float32) / 127.5 - 1; wn = wr * sm((1.7085 - pos[..., 2]) / .004) * sm((pos[..., 2] - 1.6590) / .003); n = n / np.linalg.norm(n, axis=-1, keepdims=True); n = n * (1 - wn)[..., None] + n0 * wn[..., None]; n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ao0 = O[..., 0] / 255.; wa = sm((edt((ao0 > .30) | (~face & (inner > 0))) - 10) / 22.) * wn; ao = 1 - (1 - ao0) * wa; ro = O[..., 1] / 255. * wr + rough * (1 - wr)
    Image.fromarray(srgb(out)).save(T + "gp_face_a.png"); Image.fromarray(np.round(n * 127.5 + 127.5).clip(0, 255).astype(np.uint8)).save(T + "gp_face_n.png"); Image.fromarray(np.dstack([ao * 255, ro * 255, np.zeros((h, w))]).round().clip(0, 255).astype(np.uint8)).save(T + "gp_face_orm.png"); print(f"face sheet {w} x {h}, {wr[face].mean() * 100:.0f} % of the face from the portrait")


if __name__ == "__main__": sheet()
