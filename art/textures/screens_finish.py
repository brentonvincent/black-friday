"""Second step of screens.py: ~/gen3d/.venv/bin/python art/textures/screens_finish.py
Backlight falls off toward the edges, black glows a little; plus one smudged glass (roughness) for every screen."""
import os
import numpy as np, cv2
from scipy import ndimage as ndi
from texlib import *
def finish(n, w, h):
    f = os.path.join(TMP, f"scr_{n}.png")
    if not os.path.exists(f): return print("[screen]", n, "not drawn yet")
    a = np.asarray(Image.open(f).convert("RGB"), np.float32) / 255; c = cv2.resize(lin(a), (w, h), interpolation=cv2.INTER_AREA); y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = x / w * 2 - 1, y / h * 2 - 1; g = np.random.default_rng(len(n)); soft = ndi.gaussian_filter(g.standard_normal((h // 8, w // 8)), 12); soft = cv2.resize((soft / soft.std()).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    c *= (1.03 - .13 * np.maximum(np.abs(u) ** 6, np.abs(v) ** 6) - .05 * (u * u + v * v) * .5 + .012 * soft)[..., None]; c = .0022 * np.array([.8, .95, 1.2], np.float32) + c * .985; write(os.path.join(TEX, f"screen_{n}_e.png"), np.clip(srgb(c) * 255 + .5, 0, 255).astype(np.uint8)); print("[screen]", n, (w, h), "mean light", np.round(c.mean((0, 1)), 3))
def glass(n=512):
    """Finger marks, one careless wipe and dust: only the roughness changes."""
    g = np.random.default_rng(4); r = np.full((n, n), .085, np.float32); r += .045 * step(-.4, 1.8, noise(n, 1.4, 2, 40, 1)); wipe = noise(n, .8, 3, 200, 2, ax=.12); r += .06 * step(.5, 2.0, wipe) * step(-.2, 1.2, noise(n, 1.6, 1, 8, 3)); Y, X = np.mgrid[0:n, 0:n].astype(np.float32); whorl = noise(n, 1.2, 4, 40, 4)
    for _ in range(26):
        cx, cy = g.normal(.5, .23) * n, g.normal(.56, .20) * n; a = g.uniform(-.5, .5); s = g.uniform(7, 12); dx, dy = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a), -(X - cx) * math.sin(a) + (Y - cy) * math.cos(a); d = np.sqrt((dx / s) ** 2 + (dy / (s * 1.35)) ** 2); m = step(1.05, .75, d) * (.55 + .45 * np.sin(d * 11 + whorl * 2.4)); dr = step(1, .2, np.abs(dx) / s) * step(0, .1, dy / n) * step(g.uniform(.12, .3), .02, dy / n) * (g.random() < .3) * .5; r += (.20 * m + .12 * dr) * g.uniform(.4, 1)
    r += .35 * step(3.0, 3.4, noise(n, 0, 120, 250, 5)); o = np.ones_like(r); write(os.path.join(TEX, "screen_glass_orm.png"), np.clip(np.dstack([o, np.clip(r, .06, .6), o * 0]) * 255 + .5, 0, 255).astype(np.uint8)); print("[screen] glass, roughness", np.percentile(r, [2, 50, 98]).round(3))
if __name__ == "__main__":
    for n in ("register", "atm", "laptop", "kiosk"): finish(n, 1024, 1024)
    for n in ("tv_a", "tv_b", "tv_c", "tv_d"): finish(n, 2048, 1024)
    glass()
