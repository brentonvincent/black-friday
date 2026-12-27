#!/usr/bin/env python3
"""Draws the launcher icon blackfriday.png: the store's price tag after a bad night. Run with ~/gen3d/.venv/bin/python tools/release/icon.py (needs numpy, cv2)."""
import json, os
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); S = 1024; rng = np.random.default_rng(5)


def mask(contours, soft=0):
    m = np.zeros((S, S), np.uint8); cv2.fillPoly(m, [np.round(c * 16).astype(np.int32) for c in contours], 255, cv2.LINE_AA, 4); m = m.astype(np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), soft) if soft else m


def over(img, m, color): return img * (1 - m[..., None]) + np.asarray(color, np.float32) * m[..., None]


y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
# evergreen plate, darker toward the bottom, a red emergency light from the upper right
glow = np.exp(-(((x - .95) / .55) ** 2 + ((y - .02) / .5) ** 2)); base = np.stack([.002 + .002 * (1 - y), .012 + .022 * (1 - y), .010 + .017 * (1 - y)], -1); img = base * (1 - .8 * glow[..., None]) + glow[..., None] * np.array([.42, .010, .006])
for _ in range(150):                                         # rain in that light
    px, py, ln = rng.random() * S, rng.random() * S, rng.uniform(30, 90); r = np.zeros((S, S), np.float32); cv2.line(r, (int(px), int(py)), (int(px - ln * .22), int(py + ln)), 1, 2, cv2.LINE_AA); img += r[..., None] * np.array([.16, .07, .06]) * rng.uniform(.2, .7) * (.15 + glow[..., None])
tag = [np.array(c, np.float32) for c in json.load(open(os.path.join(HERE, "../../art/map/logo_outline.json")))["tag"]]; allp = np.concatenate(tag); lo, hi = allp.min(0), allp.max(0); k = .76 * S / (hi[1] - lo[1]); c = (lo + hi) / 2
tag = [np.stack([(p[:, 0] - c[0]) * k + S * .5, S * .505 - (p[:, 1] - c[1]) * k], 1) for p in tag]; m = mask(tag)
img = over(img, .75 * np.roll(mask(tag, 26), (26, -16), (0, 1)), (0, 0, 0))                                             # shadow on the plate
paper = np.array([.88, .20, .030], np.float32) * (1.02 - .42 * y + .10 * (1 - x))[..., None]; grain = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 1.6); paper = paper * (1 + .06 * grain[..., None]) + glow[..., None] * np.array([.30, .02, .01])
img = img * (1 - m[..., None]) + paper * m[..., None]
edge = np.clip(m - np.roll(m, (5, 4), (0, 1)), 0, 1); img += edge[..., None] * np.array([.55, .28, .14]); edge = np.clip(m - np.roll(m, (-5, -4), (0, 1)), 0, 1); img *= 1 - .45 * edge[..., None]
for hx, hy, r in ((.655, .335, 30), (.36, .56, 34), (.60, .72, 27)):                                                    # three holes: torn rim, dark center, scorched paper
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False); q = lambda s, j: np.stack([hx * S + np.cos(a) * r * s * (1 + j * rng.normal(0, 1, 60)), hy * S + np.sin(a) * r * s * (1 + j * rng.normal(0, 1, 60))], 1).astype(np.float32)
    d = np.hypot(x * S - hx * S, y * S - hy * S); img *= 1 - .55 * (np.exp(-(d / (r * 2.1)) ** 2) * m)[..., None]
    img = over(img, mask([q(1.32, .10)]) * m, (.95, .52, .30)); img = over(img, mask([q(1.0, .06)]), (.004, .012, .010))
    for t in rng.uniform(0, 2 * np.pi, 5): cr = np.zeros((S, S), np.float32); p0 = np.array([hx * S, hy * S]) + r * np.array([np.cos(t), np.sin(t)]); pts = [p0]; [pts.append(pts[-1] + rng.uniform(10, 24) * np.array([np.cos(t + (w := rng.normal(0, .5))), np.sin(t + w)])) for _ in range(3)]; cv2.polylines(cr, [np.round(np.array(pts)).astype(np.int32)], False, 1, 4, cv2.LINE_AA); img *= 1 - .7 * (cr * m)[..., None]
img = np.clip(img, 0, None); img = img / (1 + .12 * img); rgb = np.where(img <= .0031308, img * 12.92, 1.055 * np.power(np.maximum(img, 1e-6), 1 / 2.4) - .055)
rr = np.zeros((S, S), np.float32); R = 210; g = 26; cv2.rectangle(rr, (g + R, g), (S - g - R, S - g), 1, -1); cv2.rectangle(rr, (g, g + R), (S - g, S - g - R), 1, -1)
for cx in (g + R, S - g - R):
    for cy in (g + R, S - g - R): cv2.circle(rr, (cx, cy), R, 1, -1, cv2.LINE_AA)
out = np.dstack([rgb[..., ::-1], rr]).astype(np.float32); out[..., :3] *= rr[..., None]; out = cv2.resize(out, (256, 256), interpolation=cv2.INTER_AREA); out[..., :3] /= np.maximum(out[..., 3:], 1e-4)
cv2.imwrite(os.path.join(HERE, "blackfriday.png"), np.clip(out * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
