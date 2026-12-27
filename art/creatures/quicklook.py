"""Clay pictures of a triangle soup on the CPU in a second (numba z-buffer), for judging sculpts without waiting for the GPU.
CLI: quicklook.py mesh.npz out.png [az,el az,el ...]   npz holds v, t and optionally c (vertex colors 0..1)."""
import sys, numpy as np
from numba import njit, prange, set_num_threads
set_num_threads(4)

@njit(fastmath=True)
def _raster(P, N, C, T, W, H, img, zb):
    L1 = np.array([-.45, .55, .70]); L1 /= np.sqrt((L1**2).sum()); L2 = np.array([.8, .25, .35]); L2 /= np.sqrt((L2**2).sum())
    for i in range(len(T)):
        a, b, c = T[i, 0], T[i, 1], T[i, 2]; x0, y0, x1, y1, x2, y2 = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-12: continue
        lx, hx = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, W - 1); ly, hy = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, H - 1)
        for y in range(ly, hy + 1):
            for x in range(lx, hx + 1):
                px, py = x + .5, y + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / ar; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / ar; w0 = 1 - w1 - w2
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6: continue
                z = w0 * P[a, 2] + w1 * P[b, 2] + w2 * P[c, 2]
                if z <= zb[y, x]: continue
                zb[y, x] = z; nx = w0 * N[a, 0] + w1 * N[b, 0] + w2 * N[c, 0]; ny = w0 * N[a, 1] + w1 * N[b, 1] + w2 * N[c, 1]; nz = w0 * N[a, 2] + w1 * N[b, 2] + w2 * N[c, 2]; l = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9; nx /= l; ny /= l; nz /= l
                if nz < 0: nx, ny, nz = -nx, -ny, -nz
                d1 = max(nx * L1[0] + ny * L1[1] + nz * L1[2], 0.0); d2 = max(nx * L2[0] + ny * L2[1] + nz * L2[2], 0.0); sp = max(2 * nz * d1 - L1[2], 0.0)**24; rim = (1 - nz)**3
                for k in range(3): img[y, x, k] = (w0 * C[a, k] + w1 * C[b, k] + w2 * C[c, k]) * (.20 + .30 * (.5 + .5 * ny) + .68 * d1 + .22 * d2) + .05 * sp + .06 * rim

def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v)
    for k in range(3): np.add.at(n, t[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def look(v, t, views=((90, 5), (30, 8), (0, 5), (180, 10)), size=(760, 640), color=None, center=None, span=None, n=None, ss=2):
    """az = camera azimuth: 0 looks at the front (+Y side), 90 at the right side (+X). Returns uint8 image, views side by side."""
    v = np.asarray(v, float); n = normals(v, t) if n is None else n; c = np.full((len(v), 3), .62) if color is None else np.asarray(color, float); W, H = size[0] * ss, size[1] * ss; out = []
    ctr = (v.min(0) + v.max(0)) / 2 if center is None else np.asarray(center, float); r = span or np.linalg.norm(v.max(0) - v.min(0)) * .86
    for az, el in views:
        a, e = np.radians(az), np.radians(el); fwd = -np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); right = np.cross(fwd, (0, 0, 1.0)); right /= np.linalg.norm(right); up = np.cross(right, fwd)
        q = v - ctr; s = min(W, H * 1.19) / r; P = np.stack([q @ right * s + W / 2, -(q @ up) * s + H / 2, -(q @ fwd)], 1); M = np.stack([n @ right, n @ up, -(n @ fwd)], 1)
        img = np.full((H, W, 3), .86); zb = np.full((H, W), -1e9); _raster(P, M, c, t.astype(np.int64), W, H, img, zb); img = img.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3)); out.append(img)
    return (np.clip(np.concatenate(out, 1), 0, 1) * 255).astype(np.uint8)

if __name__ == "__main__":
    from PIL import Image
    d = np.load(sys.argv[1]); vw = [tuple(float(x) for x in a.split(",")) for a in sys.argv[3:]] or [(90, 5), (30, 8), (0, 5), (180, 10)]
    Image.fromarray(look(d["v"], d["t"], vw, color=d["c"] if "c" in d else None)).save(sys.argv[2]); print(sys.argv[2], len(d["t"]), "tris", d["v"].min(0), d["v"].max(0))
