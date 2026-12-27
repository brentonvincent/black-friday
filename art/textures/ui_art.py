"""Interface marks: ~/gen3d/.venv/bin/python art/textures/ui_art.py
  ui/logo_store.png     the official Value Center logo, transparent, for dark or evergreen backgrounds (2048 x 512)
  ui/emblem_player.png  the players' stitched patch (512 x 512)          ui/emblem_liq.png  the Liquidators' stitched patch (736 x 496)
The title is made by title_logo.py."""
import subprocess, os, sys
import numpy as np, cv2
from scipy import ndimage as ndi
from texlib import *
from sign_finish import stitched, normal_edge
def draw(code, w, h, name):
    t = os.path.join(TMP, name + ".png"); subprocess.run(["python3", "-c", f"import sys; sys.dont_write_bytecode = True; sys.path.insert(0, {HERE!r})\nfrom sign_art_b import *\nfrom brand import *\n{code}\nrender(q, {w}, {h}, {t!r}, 1)"], check=True); return np.asarray(Image.open(t).convert("RGBA"), np.float32) / 255
def patch(piece, w, h, k, name):
    a = draw(f"p = Page({w}, {h}); S[{piece!r}](p, {w}, {h}); q = p.svg({w * k}, {h * k})", w * k, h * k, name); al = a[..., 3]; c, ht, ro = stitched(piece, .010 + lin(a[..., :3]) * .80, al, h * k, w * k, 5, .09 / (w * k), k); n = normal_edge(ht, .09 / (w * k)); L = np.array([-.45, .62, .64]); L /= np.linalg.norm(L); H = L + np.array([0, 0, 1.0]); H /= np.linalg.norm(H); nl = np.clip((n * L).sum(-1), 0, 1); sp = np.clip((n * H).sum(-1), 0, 1) ** 14 * .05
    out = c * (.42 + 1.05 * nl)[..., None] + sp[..., None]; write(os.path.join(TEX, "ui", name + ".png"), np.clip(np.dstack([srgb(out), np.clip(al, 0, 1)]) * 255 + .5, 0, 255).astype(np.uint8)); print("[ui]", name, out.shape)
if __name__ == "__main__":
    a = draw("p = Page(2048, 512); store_logo(p, 40, 24, 1968, 464); q = p.svg(2048, 512)", 2048, 512, "logo_store"); rgb = a[..., :3]; i = ndi.distance_transform_edt(a[..., 3] < .5, return_distances=False, return_indices=True); rgb = np.where(a[..., 3:] < .5, rgb[i[0], i[1]], rgb); write(os.path.join(TEX, "ui", "logo_store.png"), np.clip(np.dstack([rgb, a[..., 3]]) * 255 + .5, 0, 255).astype(np.uint8)); print("[ui] logo_store")
    patch("patch_player", 256, 256, 2, "emblem_player"); patch("patch_liq", 368, 248, 2, "emblem_liq")
