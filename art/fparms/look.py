"""Quick clay pictures of points and quads without Blender or a graphics card: views(P, Q, [(direction, up)...]) -> image."""
import os
import numpy as np
import work                       # sets the folder of numba, so it comes first
import numba as nb
from PIL import Image

@nb.njit(cache=True, fastmath=True)
def _raster(xy, z, tri, W, H):
    zb = np.full((H, W), 1e9); ib = np.full((H, W), -1, np.int64); bc = np.zeros((H, W, 3), np.float32)
    for t in range(len(tri)):
        a, b, c = tri[t]; x0, y0 = xy[a]; x1, y1 = xy[b]; x2, y2 = xy[c]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if ar >= 0: continue
        for y in range(max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1) + 1):
            for x in range(max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1) + 1):
                px, py = x + .5, y + .5; w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / ar; w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / ar; w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                d = w0 * z[a] + w1 * z[b] + w2 * z[c]
                if d < zb[y, x]: zb[y, x] = d; ib[y, x] = t; bc[y, x, 0] = w0; bc[y, x, 1] = w1; bc[y, x, 2] = w2
    return zb, ib, bc

def view(P, Q, N, d, up, size=520, wire=True, color=None, center=None, span=None):
    f = np.asarray(d, float); f = f / np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)     # looking along f
    tri = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if Q.shape[1] == 4 else Q; c = (P.min(0) + P.max(0)) / 2 if center is None else np.asarray(center); s = span or np.linalg.norm(P.max(0) - P.min(0)) * .92; k = size / s
    p = P - c; xy = np.stack([p @ r * k + size / 2, size / 2 - p @ u * k], 1); z = p @ f; zb, ib, bc = _raster(xy, z, tri, size, size)
    img = np.full((size, size, 3), .16); m = ib >= 0; t = tri[ib[m]]; n = (N[t] * bc[m][:, :, None]).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); L = r * -.45 + u * .75 - f * .6; L = L / np.linalg.norm(L); K = r * .8 + u * .1 - f * .3; K = K / np.linalg.norm(K)
    base = np.array([.72, .70, .68]) if color is None else (color[t] * bc[m][:, :, None]).sum(1); sh = .16 + .8 * np.maximum(n @ L, 0)[:, None] + .25 * np.maximum(n @ K, 0)[:, None]; img[m] = base * sh
    if wire and Q.shape[1] == 4:                          # quad edges
        b = bc[m]; pix = 1 / k; T0 = ib[m] < len(Q); area = np.linalg.norm(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]), axis=1); h = np.stack([area / np.linalg.norm(P[t[:, 2]] - P[t[:, 1]], axis=1), area / np.linalg.norm(P[t[:, 0]] - P[t[:, 2]], axis=1), area / np.linalg.norm(P[t[:, 1]] - P[t[:, 0]], axis=1)], 1) * b; h[T0, 1] = 1e9; h[~T0, 2] = 1e9
        img[m] = np.where((h.min(1) < pix * .7)[:, None], img[m] * .45, img[m])
    return img

def save(path, pics, cols=3):
    h, w = pics[0].shape[:2]; rows = (len(pics) + cols - 1) // cols; o = np.zeros((rows * h, cols * w, 3))
    for i, p in enumerate(pics): o[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = p
    Image.fromarray((np.clip(o, 0, 1) ** (1 / 1.6) * 255).astype(np.uint8)).save(path)

SIX = [((0, -1, 0), (0, 0, -1)), ((0, 1, 0), (0, 0, -1)), ((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((.5, -.5, -.75), (0, 1, 0)), ((-.3, .6, -.7), (0, 1, 0))]
