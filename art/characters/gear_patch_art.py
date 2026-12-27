"""Black Friday - the two velcro patches as one small texture set: gear_patch_a/_n/_orm (1024 x 512).
Left 60 %: Liquidators (rust, percent sign of two bullet holes and a slash). Right 40 %: players (dark red, cart in a crosshair). Both use the emblems of the interface, so there is only one drawing of each.
~/gen3d/.venv/bin/python art/characters/gear_patch_art.py && build/tools/bfcook art/out/tex data/tex gear_patch
"""
import os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); T = f"{ROOT}/art/out/tex"; W, H = 1024, 512; h = 410
A = np.zeros((H, W, 3), np.float32); Z = np.zeros((H, W), np.float32); RO = np.full((H, W), .92, np.float32); AO = np.ones((H, W), np.float32); rng = np.random.RandomState(4)
def noise(s, w, hh): n = G(rng.randn(hh, w), s, mode="wrap"); return n / n.std()
for name, x0, w, base in (("emblem_liq", 0, 614, (140, 47, 27)), ("emblem_player", 614, 410, (96, 24, 28))):
    im = Image.open(f"{T}/ui/{name}.png").convert("RGBA"); k = im.getbbox(); im = im.crop(k).resize((w, h), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; al = a[..., 3:]; rgb = a[..., :3] * al + (1 - al) * np.array(base, np.float32) / 255 * .55
    lin = rgb ** 2.2; lum = lin.mean(-1); white = np.clip((rgb.min(-1) - .42) / .25, 0, 1)                                   # thread that stands up
    goal = (np.array(base, np.float32) / 255) ** 2.2; ground = white < .1; lin *= np.where(white[..., None] > .5, 1., goal / np.maximum(np.median(lin[ground], 0), 1e-4))          # the exact color of the design document
    yy, xx = np.mgrid[0:h, 0:w]; edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)); rim = np.clip((28 - edge) / 5, 0, 1)
    twill = .5 + .5 * np.sin((xx + yy * 1.4) * 2 * np.pi / 6.5); thread = .5 + .5 * np.sin((xx * .35 + yy) * 2 * np.pi / 5.); stitch = .5 + .5 * np.sin(np.where(np.minimum(xx, w - 1 - xx) < np.minimum(yy, h - 1 - yy), yy, xx) * 2 * np.pi / 6.)
    z = .25 * twill * (1 - white) * (1 - rim) + white * (1.4 + .55 * thread) + rim * (1.6 + .6 * stitch) - 1.2 * np.clip((5 - edge) / 5, 0, 1) ** 2
    grime = np.clip(.5 + .35 * noise(34, w, h) + .15 * noise(9, w, h), 0, 1); fade = np.clip(.5 + .5 * noise(60, w, h), 0, 1); lin = lin * (1 - .42 * np.clip(grime * 1.5 - .55, 0, 1)[..., None]) * (.86 + .18 * fade[..., None]) * (.80 + .22 * np.clip(z / 1.8, 0, 1))[..., None]; g = lin.mean(-1, keepdims=True); lin = lin * .92 + g * .08
    s = slice(H - h, H), slice(x0, x0 + w); A[s] = lin; Z[s] = z; RO[s] = np.clip(.90 - .10 * white + .06 * grime, 0, 1); AO[s] = np.clip(.72 + .28 * np.clip(z / 1.2, 0, 1), 0, 1)
A[:H - h] = A[H - h + 3][None]; Z = G(Z, .7); gx = np.gradient(Z, axis=1); gy = -np.gradient(Z, axis=0); n = np.stack([-gx * 1.3, -gy * 1.3, np.ones_like(Z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
sv = lambda n_, x: Image.fromarray(np.round(np.clip(x, 0, 1) * 255).astype(np.uint8)).save(f"{T}/{n_}.png"); sv("gear_patch_a", np.clip(A, 0, 1) ** (1 / 2.2)); sv("gear_patch_n", n * .5 + .5); sv("gear_patch_orm", np.stack([AO, RO, np.zeros_like(AO)], -1)); print("gear_patch written")
