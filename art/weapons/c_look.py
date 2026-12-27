"""Quick look at finished meshes of data/mesh without Blender and without the graphics card (a second or two):
    ~/gen3d/.venv/bin/python -B art/weapons/c_look.py wpn_bazooka aim [--out a.png] [--fov 41.25] [--size 1280x720] [--hide rocket] [--pose x,y,z,yaw,pitch,roll]
Views: aim (from iron_eye), hip (pose in centimeters and degrees as in data/viewmodel), left right top bottom front back leftq rightq rearq. Every part is drawn at its socket.
For aim it prints how much of the picture the gun covers, and how far from the middle it stays free."""
import argparse, glob, math, os, sys
import numpy as np, numba
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a_check as a
from PIL import Image

SKIP = ("world", "magx", "irons_down")


@numba.njit(cache=True)
def _raster(P, z, tri, W, H, k):
    """P: view space triangles (x right, y up, -z ahead). Keeps the nearest triangle per pixel."""
    for t in range(len(P)):
        a = P[t]
        if a[0, 2] > -.02 and a[1, 2] > -.02 and a[2, 2] > -.02: continue
        # clip against the near plane
        poly = np.empty((4, 3)); n = 0
        for i in range(3):
            p, q = a[i], a[(i + 1) % 3]; ip, iq = p[2] <= -.02, q[2] <= -.02
            if ip: poly[n] = p; n += 1
            if ip != iq:
                u = (-.02 - p[2]) / (q[2] - p[2]); poly[n] = p + (q - p) * u; n += 1
        for j in range(1, n - 1):
            v = np.empty((3, 3)); v[0] = poly[0]; v[1] = poly[j]; v[2] = poly[j + 1]
            x = [-v[i, 0] / v[i, 2] * k + W / 2 for i in range(3)]; y = [v[i, 1] / v[i, 2] * k + H / 2 for i in range(3)]
            d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
            if abs(d) < 1e-12: continue
            for r in range(max(0, int(np.floor(min(y)))), min(H, int(np.ceil(max(y))) + 1)):
                for c in range(max(0, int(np.floor(min(x)))), min(W, int(np.ceil(max(x))) + 1)):
                    px, py = c + .5, r + .5; u = ((px - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py - y[0])) / d; w = ((x[1] - x[0]) * (py - y[0]) - (px - x[0]) * (y[1] - y[0])) / d
                    if u >= 0 and w >= 0 and u + w <= 1:
                        q = -1 / ((1 - u - w) / v[0, 2] + u / v[1, 2] + w / v[2, 2])
                        if q < z[r, c]: z[r, c] = q; tri[r, c] = t


def gather(name, hide=(), only=()):
    """[(triangles, 4x4, material)] of the body and every part at its socket."""
    b = a.load(name)
    if b is None: raise SystemExit(f"no mesh {name}")
    out = [(t, np.eye(4), m) for m, t in b["tri"].items()] if not only or "body" in only else []
    for p in sorted(glob.glob(os.path.join(a.ROOT, f"data/mesh/{name}_*.bfm"))):
        k = os.path.basename(p)[len(name) + 1:-4]
        if k in SKIP or k in hide or k.split("_")[0] in SKIP or (only and k not in only): continue
        q = a.load(os.path.basename(p)[:-4])
        if k in b["socket"]: out += [(t, b["socket"][k], m) for m, t in q["tri"].items()]
        elif k == "nose":                                            # one for each socket nose_0 .. nose_3 of the pack
            mag = a.load(name + "_mag")
            for s, M in (mag["socket"].items() if mag and "mag" not in hide else ()):
                if s.startswith("nose_"): out += [(t, b["socket"]["mag"] @ M, m) for m, t in q["tri"].items()]
    return b, out


def turn(yaw, pitch, roll):
    y, p, r = (math.radians(v) for v in (yaw, pitch, roll)); Y = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]]); X = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]]); Z = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]]); return Y @ X @ Z


def draw(items, view, fov, size, tint=None):
    """view = 4x4 camera matrix (camera to gun). Returns shaded picture, distance picture."""
    W, H = size; k = H / 2 / math.tan(math.radians(fov) / 2); inv = np.linalg.inv(view); T = []; C = []
    for t, M, m in items: A = inv @ M; T.append(t @ A[:3, :3].T + A[:3, 3]); C.append(np.full(len(t), abs(hash(m)) % 7 if m in ("optic_glass",) else 0))
    T = np.ascontiguousarray(np.concatenate(T)); z = np.full((H, W), np.inf); tri = -np.ones((H, W), np.int64); _raster(T, z, tri, W, H, k)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; hit = tri >= 0; N = n[np.maximum(tri, 0)]; r, c = np.mgrid[:H, :W]; D = np.stack([(c + .5 - W / 2) / k, -(r + .5 - H / 2) / k, -np.ones((H, W))], 2); D /= np.linalg.norm(D, axis=2, keepdims=True); N = np.where((N * D).sum(2, keepdims=True) > 0, -N, N)
    L = np.array([-.45, .75, .48]); L /= np.linalg.norm(L); L2 = np.array([.8, .1, .3]); L2 /= np.linalg.norm(L2); s = .16 + .62 * np.clip((N * L).sum(2), 0, 1) + .20 * np.clip((N * L2).sum(2), 0, 1) + .18 * np.clip(1 + (N * D).sum(2), 0, 1) ** 2
    im = np.where(hit[..., None], np.stack([s, s, s], 2), np.array([.23, .27, .33])); return (np.clip(im, 0, 1) ** .8 * 255).astype(np.uint8), z


def look(p, t, up=(0, 1, 0)):
    p, t = np.array(p, float), np.array(t, float); b = p - t; b /= np.linalg.norm(b); r = np.cross(up, b); r /= np.linalg.norm(r); M = np.eye(4); M[:3, 0] = r; M[:3, 1] = np.cross(b, r); M[:3, 2] = b; M[:3, 3] = p; return M


def free_circle(z, fov):
    """Radius (share of half the picture height) of the largest free circle round the middle, the sight itself (nearer than .45 m and thin) left out."""
    H, W = z.shape; r, c = np.mgrid[:H, :W]; d = np.hypot(r + .5 - H / 2, c + .5 - W / 2) / (H / 2); far = np.isfinite(z) & (z > .30); return float(d[far].min()) if far.any() else 9.0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("view"); ap.add_argument("--out", default=""); ap.add_argument("--fov", type=float, default=0); ap.add_argument("--size", default="1280x720"); ap.add_argument("--hide", default=""); ap.add_argument("--only", default=""); ap.add_argument("--pose", default="13,-20,-30,1,1.5,-1"); o = ap.parse_args(); size = tuple(int(v) for v in o.size.split("x"))
    b, items = gather(o.name, [h for h in o.hide.split(",") if h], [h for h in o.only.split(",") if h]); allp = np.concatenate([(t.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) for t, M, _ in items]); lo, hi = allp.min(0), allp.max(0); m = (lo + hi) / 2; L = (hi - lo).max()
    if o.view == "aim":
        for fov in ([o.fov] if o.fov else [41.25, 65.0]):
            im, z = draw(items, b["socket"]["iron_eye"], fov, size); H, W = z.shape; hit = np.isfinite(z); print(f"{o.name} at {fov} degrees: covers {hit.mean() * 100:.1f} % of the picture; right half {hit[:, W // 2:].mean() * 100:.1f} %, left half {hit[:, :W // 2].mean() * 100:.1f} %, above the middle {hit[:H // 2].mean() * 100:.1f} %; everything but the sight stays {free_circle(z, fov) * 100:.0f} % of half the height away from the middle"); Image.fromarray(im).save((o.out or f"/tmp/{o.name}_aim.png").replace(".png", f"_{fov:.0f}.png"))
        return
    if o.view == "hip":
        x, y, zz, yaw, pitch, roll = (float(v) for v in o.pose.split(",")); M = np.eye(4); M[:3, :3] = turn(yaw, pitch, roll); M[:3, 3] = np.array([x, y, zz]) * .01; im, z = draw(items, np.linalg.inv(M), o.fov or 53.3, size); hit = np.isfinite(z); print(f"{o.name} at the hip: covers {hit.mean() * 100:.1f} % of the picture, everything stays {free_circle(z, 53) * 100:.0f} % away from the middle")
    else:
        D = dict(left=(-1, 0, 0), right=(1, 0, 0), top=(0, 1, .001), bottom=(0, -1, .001), front=(-.25, .12, -1), back=(-.3, .25, 1), leftq=(-.8, .35, -.6), rightq=(.7, .35, .7), rearq=(-.7, .5, .75), frontq=(.7, .3, -.7))[o.view]; D = np.array(D, float); D /= np.linalg.norm(D); f = o.fov or 24; dist = L * .56 / math.tan(math.radians(f / 2)) / min(1.78, size[0] / size[1]) * (1.05 if o.view in ("left", "right", "top", "bottom") else 1.0); im, z = draw(items, look(m + D * dist, m), f, size)
    Image.fromarray(im).save(o.out or f"/tmp/{o.name}_{o.view}.png")


if __name__ == "__main__": main()
