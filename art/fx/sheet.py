#!/usr/bin/env python3
"""Draws sprites on one sheet to judge them: left on a dark floor, right on a mid gray wall, lit from the upper left.  sheet.py out.png name [name...]   (from art/fx/frames)"""
import os, sys, numpy as np, cv2
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from lib import srgb, fire_color
ADD = {'spark', 'glow', 'streak', 'tracer', 'star', 'electric', 'muzzle_a', 'muzzle_b', 'muzzle_c'}
def show(name, f, heat=1.5, cell=None, most=16):
    n = f.shape[0]; pick = np.arange(n) if n <= most else np.linspace(0, n - 1, most).round().astype(int); rows = []
    for bg in (np.array([.012, .013, .016]), np.array([.20, .20, .20])):
        row = []
        for i in pick:
            p = f[i]; c, a, nx, ny, g, th = p[..., :3], p[..., 3:4], p[..., 4], p[..., 5], p[..., 6], p[..., 7:8]; nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, .05, 1)); L = np.array([-.45, .62, .64]); d = (nx * L[0] + ny * L[1] + nz * L[2])[..., None]; t = i / max(n - 1, 1); tint = .17 if name == 'fire' else 1.; hot = 9. * (1 - t) ** 2 if name == 'fire' else heat
            light = 1. if name in ADD else tint * (.35 + 1.0 * (np.clip((d + .4) / 1.4, 0, 1) + .9 * th * np.clip(.35 - .65 * d, 0, 1))); px = bg * (1 - a * (0 if name in ADD else 1)) + c * light + (fire_color(g) * a * hot if g.max() > .02 else 0); row.append(px)
        rows.append(np.concatenate(row, 1))
    im = np.concatenate(rows, 0); im = im / (1 + .25 * im)
    if cell: k = cell / f.shape[1]; im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_NEAREST)
    return (srgb(im) * 255).astype(np.uint8)
def main():
    out, names = sys.argv[1], sys.argv[2:]; ims = []
    for n in names:
        p = n if n.endswith('.npz') else os.path.join(here, 'frames', n + '.npz'); f = np.load(p)['f'].astype(np.float32); im = show(os.path.basename(p)[:-4], f, cell=128 if f.shape[1] <= 128 else 256); im = cv2.copyMakeBorder(im, 20, 4, 4, 4, cv2.BORDER_CONSTANT, value=(40, 30, 20)); cv2.putText(im, os.path.basename(p)[:-4], (6, 15), cv2.FONT_HERSHEY_SIMPLEX, .45, (230, 230, 230), 1, cv2.LINE_AA); ims.append(im)
    W = 2080; rows, cur, x, h = [], [], 0, 0
    for im in ims:
        if im.shape[1] > W: im = cv2.resize(im, (W, int(im.shape[0] * W / im.shape[1])), interpolation=cv2.INTER_AREA)
        if x + im.shape[1] > W and cur: rows.append((cur, h)); cur, x, h = [], 0, 0
        cur.append(im); x += im.shape[1]; h = max(h, im.shape[0])
    rows.append((cur, h)); sheet = np.full((sum(r[1] for r in rows), W, 3), 18, np.uint8); y = 0
    for r, h in rows:
        x = 0
        for im in r: sheet[y:y + im.shape[0], x:x + im.shape[1]] = im; x += im.shape[1]
        y += h
    cv2.imwrite(out, sheet[..., ::-1])
if __name__ == '__main__': main()
