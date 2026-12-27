"""Quick clay pictures of meshes on the processor (no window, no graphics card): views(list of (V, F, color), "out.png", yaw angles, box)."""
import os
import numpy as np
import gp_work
import numba as nb


@nb.njit(cache=True, fastmath=True)
def _raster(P, N, C, F, img, zb, light, two):
    h, w = zb.shape
    for t in range(len(F)):
        a, b, c = P[F[t, 0]], P[F[t, 1]], P[F[t, 2]]; D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-12 or (D > 0 and not two): continue
        x0, x1 = int(max(0, min(a[0], b[0], c[0]))), int(min(w - 1, max(a[0], b[0], c[0]) + 1)); y0, y1 = int(max(0, min(a[1], b[1], c[1]))), int(min(h - 1, max(a[1], b[1], c[1]) + 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5 - a[0], y + .5 - a[1]; v = (px * (c[1] - a[1]) - (c[0] - a[0]) * py) / D; u = ((b[0] - a[0]) * py - px * (b[1] - a[1])) / D; s = 1 - u - v
                if u < 0 or v < 0 or s < 0: continue
                z = a[2] * s + b[2] * v + c[2] * u
                if z >= zb[y, x]: continue
                n0 = N[F[t, 0], 0] * s + N[F[t, 1], 0] * v + N[F[t, 2], 0] * u; n1 = N[F[t, 0], 1] * s + N[F[t, 1], 1] * v + N[F[t, 2], 1] * u; n2 = N[F[t, 0], 2] * s + N[F[t, 1], 2] * v + N[F[t, 2], 2] * u; l = np.sqrt(n0 * n0 + n1 * n1 + n2 * n2) + 1e-9; n0 /= l; n1 /= l; n2 /= l
                zb[y, x] = z; k = .16 + .20 * (n1 * -.5 + .5)
                for i in range(len(light)): q = n0 * light[i, 0] + n1 * light[i, 1] + n2 * light[i, 2]; k += light[i, 3] * max(q, 0.)
                back = D > 0
                for i in range(3): col = C[F[t, 0], i] * s + C[F[t, 1], i] * v + C[F[t, 2], i] * u; img[y, x, i] = col * k * (.45 if back else 1.)


def vnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.stack([np.bincount(F.reshape(-1), np.repeat(n[:, k], 3), len(V)) for k in range(3)], 1); return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-15)


def tris(F): F = np.asarray(F); return F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def view(meshes, yaw=0., pitch=5., center=(0, 0, 1.), size=1.2, res=(700, 900), two=True, ss=2):
    """size = height of the picture in metres (orthographic). yaw 0 looks at the front (+Y), 90 at the person's right side... V in metres, Z up."""
    w, h = res[0] * ss, res[1] * ss; img = np.zeros((h, w, 3)) + (.30, .32, .35); zb = np.full((h, w), 1e9); y, p = np.radians(yaw), np.radians(pitch); f = np.array((-np.sin(y) * np.cos(p), -np.cos(y) * np.cos(p), -np.sin(p))); r = np.array((-np.cos(y), np.sin(y), 0)); u = np.cross(r, f); L = []
    for d, k in (((-.55, -.55, -.62), .75), ((.8, -.1, -.35), .28), ((.1, -.8, .4), .18)): d = np.array(d); L.append([*(d / np.linalg.norm(d)), k])
    for m in meshes:
        V, F = np.asarray(m[0], float), tris(m[1]); c = m[2] if len(m) > 2 and m[2] is not None else (.6, .6, .6); C = np.broadcast_to(np.asarray(c, float), (len(V), 3)).copy() if np.ndim(c) == 1 else np.asarray(c, float); N = m[3] if len(m) > 3 else vnormals(V, F); d = V - np.asarray(center, float); s = h / size
        P = np.stack([w / 2 + d @ r * s, h / 2 - d @ u * s, d @ f], 1); Nv = np.stack([N @ r, -(N @ u), N @ f], 1); _raster(P, np.ascontiguousarray(Nv), C, F.astype(np.int64), img, zb, np.array(L), two)
    img = img.reshape(h // ss, ss, w // ss, ss, 3).mean((1, 3)); return (np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def views(meshes, out, yaws=(0, 90, 180, 270), **kw):
    from PIL import Image
    Image.fromarray(np.concatenate([view(meshes, yaw=y, **kw) for y in yaws], 1)).save(out); return out
