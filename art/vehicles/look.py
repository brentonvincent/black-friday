"""Pictures of a vehicle on the processor, without Blender, without the graphics card and with little memory: rays against the model that hard.save_npz wrote.
  tools/room.sh 1 <helper python> -B art/vehicles/look.py <x.npz> out.jpg [--tex gunheli] [--views side,front,back,top,low,q1,q2,q3] [--size 900x600] [--cols 2] [--cam x,y,z --to x,y,z] [--fov 40] [--bone body] [--night] [--moved 20:1.25,.52,.8]
--tex reads art/out/tex/<name>_a/_n/_orm/_e.png, without it the model is gray clay with a color per paint zone when --zones is given. Shadows, sky light with occlusion, a simple highlight and a mirror of the sky."""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "creatures"))
import texkit as tk
from texkit import smooth
from PIL import Image

VIEWS = {"side": ((-15, .2, 2.4), (0, -1.6, 1.9)), "right": ((15, .2, 2.4), (0, -1.6, 1.9)), "front": ((0, 13, 1.6), (0, 0, 1.9)), "back": ((0, -17, 2.6), (0, 0, 2.0)), "top": ((.01, -1.9, 19), (0, -2, 0)), "low": ((-7, 9, -4.5), (0, .2, 1.6)), "q1": ((-7.5, 9.5, 3.2), (0, -.6, 1.7)), "q2": ((8, 8, .6), (0, -.6, 1.7)), "q3": ((-8, -9, 4.6), (0, -1.8, 1.9)), "nose": ((-3.2, 5.6, 1.9), (0, 1.8, 1.6)), "engine": ((3.6, -4.2, 4.2), (0, -1.0, 2.7)), "door": ((-4.6, .6, 1.7), (0, -.9, 1.7)), "wing": ((-3.4, 3.4, 1.0), (-1.0, .5, 1.2)), "tail": ((3.8, -9.6, 3.6), (0, -6.6, 2.8))}


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def load(p, srgb=False):
    if not os.path.exists(p): return None
    a = np.asarray(Image.open(p).convert("RGB"), np.float32) / 255; return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055)**2.4) if srgb else a
def pick(im, uv):
    h, w = im.shape[:2]; x, y = (uv[:, 0] % 1) * w - .5, ((1 - uv[:, 1]) % 1) * h - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]; g = lambda a, b: im[b % h, a % w]; return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy


def sky(d, night):
    """What a mirror sees: bright clouds at the horizon, darker above, wet asphalt below."""
    z = d[:, 2]; up = smooth(-.02, .25, z); base = np.array([.10, .13, .19]) if night else np.array([.55, .60, .66]); hor = np.array([.30, .30, .33]) if night else np.array([.95, .93, .90]); low = np.array([.018, .018, .020]) if night else np.array([.16, .15, .14]); c = hor * np.exp(-(z / .16)**2)[:, None] + base * up[:, None] * (1 - .4 * np.clip(z, 0, 1))[:, None]; return np.where((z < 0)[:, None], low + hor * np.exp(-(z / .05)**2)[:, None] * .6, c)


def shoot(m, tex, cam, to, W, H, fov, zones, night, rays=20):
    cam, to = np.array(cam, float), np.array(to, float); f = unit(to - cam); r = unit(np.cross(f, (0, 0, 1.0))); u = np.cross(r, f); k = np.tan(np.radians(fov) / 2); y, x = np.mgrid[0:H, 0:W]; sx, sy = (x + .5) / W * 2 - 1, 1 - (y + .5) / H * 2; D = unit(f + r * (sx.ravel() * k * W / H)[:, None] + u * (sy.ravel() * k)[:, None]); O = np.repeat(cam[None], len(D), 0)
    t, i, a, b = m["bvh"].cast(O, D, 1e9); hit = i >= 0; img = sky(D, night) * (.5 if night else .75); gz = -(cam[2] - m["floor"]) / np.minimum(D[:, 2], -1e-6); gnd = (~hit) & (D[:, 2] < -.01) & (gz < 60) & (cam[2] > m["floor"])
    L1, L2 = unit(np.array([-.55, .60, .80])), unit(np.array([.8, -.7, .35]))
    if gnd.any():
        P = O[gnd] + D[gnd] * gz[gnd, None]; ao = m["bvh"].ao(P, np.tile([0, 0, 1.0], (len(P), 1)), 8, 3.0); s, _, _, _ = m["bvh"].cast(P + [0, 0, .01], np.tile(L1, (len(P), 1)), 1e9); img[gnd] = (.16 if not night else .02) * (ao[:, None] * .7 + .9 * np.isinf(s)[:, None])
    ix = i[hit]; w = np.stack([1 - a[hit] - b[hit], a[hit], b[hit]], 1); P = O[hit] + D[hit] * t[hit, None]; N = unit(np.einsum("ij,ijk->ik", w, m["n"][ix])); V = -D[hit]; back = (N * V).sum(1) < 0; N[back] *= -1; uv = np.einsum("ij,ijk->ik", w, m["uv"][ix])
    alb = np.full((len(ix), 3), .34); rough = np.full(len(ix), .55); metal = np.zeros(len(ix)); occ = np.ones(len(ix)); emit = np.zeros((len(ix), 3))
    if zones: h = np.array([(np.sin(z * 12.9898) * 43758.5453) % 1 for z in range(64)]); q = h[m["zone"][ix]]; alb = .20 + .35 * np.stack([q, (q * 7.3) % 1, (q * 13.7) % 1], 1)
    if tex and tex["a"] is not None:
        alb = pick(tex["a"], uv); g = m["glass"][ix]
        if tex["orm"] is not None: o = pick(tex["orm"], uv); occ, rough, metal = o[:, 0], np.clip(o[:, 1], .05, 1), o[:, 2]
        if tex["n"] is not None: tn = pick(tex["n"], uv) * 2 - 1; T = unit(m["T"][ix] - N * (m["T"][ix] * N).sum(1, keepdims=True)); Bt = np.cross(N, T) * m["hand"][ix][:, None]; N = unit(T * tn[:, :1] + Bt * tn[:, 1:2] + N * tn[:, 2:3])
        if tex["e"] is not None: emit = pick(tex["e"], uv) * 6
        alb[g] = .012; rough[g] = .05; metal[g] = 0
    ao = m["bvh"].ao(P, N, rays, 1.2) * occ; f0 = .04 * (1 - metal)[:, None] + alb * metal[:, None]; dif = alb * (1 - metal)[:, None]; R = unit(2 * (N * V).sum(1, keepdims=True) * N - V); nv = np.clip((N * V).sum(1), .02, 1); fr = f0 + (np.maximum(1 - rough[:, None], f0) - f0) * ((1 - nv)**5)[:, None]
    out = dif * (ao * (.55 + .45 * N[:, 2]))[:, None] * (np.array([.42, .46, .52]) if not night else np.array([.05, .065, .095])) + sky(R, night) * fr * (ao * (1 - .55 * rough))[:, None]
    for L, c, sh in ((L1, np.array([2.6, 2.45, 2.2]) if not night else np.array([.55, .46, .36]), True), (L2, np.array([.55, .65, .85]) * (1 if not night else .35), False)):
        nl = np.clip(N @ L, 0, 1); vis = np.ones(len(P))
        if sh: s, _, _, _ = m["bvh"].cast(P + N * .004, np.tile(L, (len(P), 1)), 1e9); vis = np.isinf(s).astype(float)
        h = unit(V + L); nh = np.clip((N * h).sum(1), 0, 1); a2 = np.maximum(rough**2, .02)**2; d = a2 / np.maximum(np.pi * (nh * nh * (a2 - 1) + 1)**2, 1e-6); out += c * (nl * vis)[:, None] * (dif / np.pi * 1.0 + f0 * (d * .25 / np.maximum(.35, nv))[:, None])
    img[hit] = out + emit; img = img * 1.15; img = np.clip((img * (2.51 * img + .03)) / (img * (2.43 * img + .59) + .14), 0, 1); return (tk.srgb(img).reshape(H, W, 3) * 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("npz"); ap.add_argument("out"); [ap.add_argument(k, default=d) for k, d in (("--tex", ""), ("--views", "q1,q2,side,q3"), ("--size", "900x600"), ("--cols", "2"), ("--cam", ""), ("--to", ""), ("--fov", "40"), ("--bone", ""), ("--moved", ""))]; ap.add_argument("--night", action="store_true"); ap.add_argument("--zones", action="store_true"); ap.add_argument("--ss", type=int, default=1); q = ap.parse_args([a if not (i and sys.argv[1:][i - 1] in ("--cam", "--to")) else " " + a for i, a in enumerate(sys.argv[1:])])
    d = dict(np.load(q.npz)); v = d["v"].astype(float); vb = d["vb"]; names = [str(b) for b in d["bones"]]; t = d["t"]; keep = np.ones(len(t), bool)
    if q.bone: keep = np.isin(vb[t[:, 0]], [names.index(b) for b in q.bone.split(",")])
    for w in filter(None, q.moved.split(";")):                      # bone:x,y,z,... puts a part that was modelled elsewhere to its place, several places make copies
        b, p = w.split(":"); b, off = b.split("@"); ids = np.nonzero(vb == names.index(b))[0]; sel = np.isin(t[:, 0], ids); base = v.copy(); tris = np.nonzero(sel)[0]
        for k, pos in enumerate(p.split("/")):
            pos = np.array([float(x) for x in pos.split(",")])
            if k == 0: v[ids] = base[ids] - [0, float(off), 0] + pos
            else:
                n0 = len(v); re = np.full(len(vb), -1); re[ids] = np.arange(len(ids)) + n0; v = np.vstack([v, base[ids] - [0, float(off), 0] + pos]); t = np.vstack([t, re[t[tris]]]); vb = np.concatenate([vb, vb[ids]])
                for a in ("n", "uv", "zone"): d[a] = np.concatenate([d[a], d[a][tris]])
                keep = np.concatenate([keep, np.ones(len(tris), bool)])
    t = t[keep]; m = dict(n=d["n"][keep].astype(float), uv=d["uv"][keep].astype(float), zone=d["zone"][keep]); zn = [str(z) for z in d["zones"]]; m["glass"] = m["zone"] == (zn.index("glass") if "glass" in zn else -1); m["bvh"] = tk.Bvh(v, t); m["floor"] = v[t].reshape(-1, 3)[:, 2].min() - .002
    c = v[t]; e1, e2 = c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]; u = m["uv"]; a1, a2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; det = a1[:, 0] * a2[:, 1] - a2[:, 0] * a1[:, 1]; det = np.where(np.abs(det) < 1e-14, 1e-14, det); m["T"] = unit((e1 * a2[:, 1:2] - e2 * a1[:, 1:2]) / det[:, None]); Bt = (e2 * a1[:, 0:1] - e1 * a2[:, 0:1]) / det[:, None]; m["hand"] = np.sign((np.cross(m["n"].mean(1), m["T"]) * Bt).sum(1)); m["hand"][m["hand"] == 0] = 1
    tex = {k: load(os.path.join(tk.TEX, f"{q.tex}_{k}.png"), k in "ae") for k in ("a", "n", "orm", "e")} if q.tex else None; W, H = (int(x) for x in q.size.split("x")); S = q.ss
    jobs = [(tuple(float(x) for x in a.split(",")), tuple(float(x) for x in b.split(","))) for a, b in zip(q.cam.split(";"), q.to.split(";") * 9)] if q.cam else [VIEWS[k] for k in q.views.split(",")]; ims = [np.asarray(Image.fromarray(shoot(m, tex, a, b, W * S, H * S, float(q.fov), q.zones, q.night)).resize((W, H), Image.LANCZOS)) for a, b in jobs]
    cols = min(int(q.cols), len(ims)); rows = -(-len(ims) // cols); big = np.zeros((rows * H, cols * W, 3), np.uint8)
    for k, im in enumerate(ims): r, c_ = divmod(k, cols); big[r * H:(r + 1) * H, c_ * W:(c_ + 1) * W] = im
    Image.fromarray(big).save(q.out, quality=90); print("[look]", q.out, len(t), "tris")


main()
