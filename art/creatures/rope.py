"""The fast rope: 12 m of thick braided rope hanging from its origin, with an eye and a steel ring at the top and a taped end. data/mesh/rope.bfm and the textures rope_a/_n/_orm.
  <helper python> -B art/creatures/rope.py tex          paints the braid, by formula
  blender -b --factory-startup -P art/creatures/rope.py -- mesh
The braid repeats every 0.32 m along the rope (v); it uses u 0..0.75, the strip u 0.78..1 holds tape and steel."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R, LEN, TILE = .0190, 12.0, .32


def tex(n=1024):
    from texkit import noise, smooth, lin, srgb, TEX
    from PIL import Image
    H, W = n, n // 2; y, x = np.mgrid[0:H, 0:W]; u, v = (x + .5) / W, 1 - (y + .5) / H; bu_, a = u / .75, None; circ = 2 * np.pi * R
    # sixteen strands, eight each way, over two under two
    S, T = bu_ * 8, v * 16; d1, d2 = (S + T / 2 * 1.0) % 1, (S - T / 2 * 1.0) % 1; i1, i2 = np.floor(S + T / 2), np.floor(S - T / 2); over = ((i1 - i2) % 2) == 0
    c1, c2 = 1 - (2 * d1 - 1)**2, 1 - (2 * d2 - 1)**2; l1, l2 = np.sin(np.pi * d2), np.sin(np.pi * d1); h = np.where(over, np.sqrt(np.clip(c1, 0, 1)) * (.55 + .45 * l1), np.sqrt(np.clip(c2, 0, 1)) * (.55 + .45 * l2))
    P = np.stack([np.cos(2 * np.pi * bu_) * .16, np.sin(2 * np.pi * bu_) * .16, np.cos(2 * np.pi * v) * .16], -1); P2 = np.concatenate([P, (np.sin(2 * np.pi * v) * .16)[..., None]], -1); q = (P2[..., :3] + P2[..., 3:] * [.31, .57, .77]).reshape(-1, 3); nz = lambda f, o=4, s=0: noise(q, f, o, s).reshape(H, W)
    # yarns inside a strand run along it
    yarn = np.where(over, np.sin(2 * np.pi * (d1 * 5 + .5 * d2)), np.sin(2 * np.pi * (d2 * 5 + .5 * d1))); hgt = h * .0022 + .00022 * yarn * h + .00025 * nz(90, 3, 1)
    base = lin("#3B3C2F"); alb = base * (.42 + .75 * h[..., None]) * (.80 + .45 * nz(8, 4, 2)[..., None]) * (1 + .10 * yarn[..., None]); tracer = over & (i1 % 8 == 3); alb = np.where(tracer[..., None], lin("#6B2A1C") * (.42 + .75 * h[..., None]), alb); dirt = smooth(.52, .78, nz(5, 5, 3)); alb = alb * (1 - .45 * dirt[..., None]) + lin("#1B1814") * .45 * dirt[..., None]
    fuzz = smooth(.62, .80, nz(160, 2, 4)) * h; alb = alb * (1 + .5 * fuzz[..., None]); ao = np.clip(.35 + .75 * h, 0, 1); rough = np.clip(.88 - .08 * h + .06 * nz(20, 3, 5), 0, 1); metal = np.zeros((H, W))
    # right strip: tape below, steel above
    st = u > .765; tape = st & (v < .55); steel = st & (v >= .55); wrap = (v / .05 + (u - .78) * 1.4) % 1; ridge = smooth(0, .10, wrap); hgt[tape] = (.0007 * ridge + .0001 * nz(60, 3, 6))[tape]; alb[tape] = (lin("#151515") * (.7 + .5 * nz(12, 4, 7)[..., None]))[tape]; ao[tape] = (.55 + .45 * ridge)[tape]; rough[tape] = .55
    hgt[steel] = (.0001 * nz(80, 3, 8))[steel]; alb[steel] = (lin("#8A8B8E") * (.75 + .4 * nz(30, 3, 9)[..., None]))[steel]; ao[steel] = 1; rough[steel] = (.30 + .25 * nz(25, 4, 10))[steel]; metal[steel] = 1
    px = TILE / H; gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) / (2 * circ / (.75 * W)); gy = -(np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) / (2 * px); nr = np.stack([-gx, -gy, np.ones_like(gx)], -1); nr /= np.linalg.norm(nr, axis=-1, keepdims=True)
    sv = lambda a, s: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(TEX, f"rope_{s}.png")); sv(srgb(np.clip(alb, .004, .9)), "a"); sv(nr * .5 + .5, "n"); sv(np.stack([ao, rough, metal], -1), "orm"); print("[tex] rope", W, H)


def mesh():
    import bl_util as bu
    import bpy
    V, F, UV = [], [], []
    def tube(pts, rad, n, u0, u1, v0, v1, turn=0.0):
        p = np.asarray(pts, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); a = np.cross(d[0], (0, 1.0, 0) if abs(d[0][1]) < .9 else (1.0, 0, 0)); a /= np.linalg.norm(a); b0 = len(V); rad = np.broadcast_to(rad, len(p)); t = np.arange(n + 1) * 2 * np.pi / n + turn
        for i in range(len(p)):
            a = a - d[i] * (a @ d[i]); a /= np.linalg.norm(a); b = np.cross(d[i], a)
            for k in range(n + 1): V.append(p[i] + rad[i] * (np.cos(t[k]) * a + np.sin(t[k]) * b)); UV.append((u0 + (u1 - u0) * k / n, v0 + (v1 - v0) * i / (len(p) - 1)))
        for i in range(len(p) - 1):
            for k in range(n): q = b0 + i * (n + 1) + k; F.append((q, q + 1, q + n + 2, q + n + 1))
        return b0
    # rope in 1.5 m lengths so that it can be cut or bent later; the lowest 14 cm are taped
    z = np.concatenate([[-.16], np.linspace(-1.5, -10.5, 7), [-LEN + .14]]); tube([(0, 0, q) for q in z], R, 9, 0, .75, (z[0]) / TILE, z[-1] / TILE)
    tube([(0, 0, -LEN + .15), (0, 0, -LEN + .148), (0, 0, -LEN + .004), (0, 0, -LEN)], [R, R * 1.12, R * 1.12, R * .80], 9, .79, .99, .02, .50); b = len(V); V.extend([(0, 0, -LEN)]); UV.append((.88, .02)); F.extend([(b - 10 + k, b - 10 + k + 1, b) for k in range(9)])
    # spliced eye: both legs leave the rope above the seizing and run around a steel thimble that hangs in the ring of the boom
    a = np.linspace(np.radians(-62), np.radians(242), 13); eye = [(0, .038 * np.cos(q), -.058 + .043 * np.sin(q)) for q in a]; tube([(0, .004, -.165)] + eye + [(0, -.004, -.165)], R * .62, 7, 0, .5, 0, 1.0); tube([(0, .0265 * np.cos(q), -.058 + .030 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 13)], .0052, 5, .80, .98, .60, .95); tube([(0, 0, -.115), (0, 0, -.117), (0, 0, -.215), (0, 0, -.217)], [R * 1.0, R * 1.24, R * 1.18, R * .95], 9, .79, .99, .02, .50)
    # fold the length into 0..1 steps so that single precision keeps the braid sharp
    o = bu.mesh("rope", V, F); lay = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops: lay.data[l.index].uv = UV[l.vertex_index]
    o.data.materials.append(bu.flat_mat("rope")); bu.bx.export_mesh(o, "rope", lods=[(1.0, 20), (.55, 1e9)])


if __name__ == "__main__": mesh() if "--" in sys.argv else tex()
