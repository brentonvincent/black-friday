"""Black Friday - what the glove is sewn from: knuckle guard, finger pads, leather palm, strap, seams. Every piece is a signed distance (mm, negative = inside) in coordinates that lie on the hand,
so the same lines give the raised shape of the game mesh here and the seams, stitches, creases and worn spots of the textures in paint.py. Right hand, mm, wrist at the origin."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig as R, shape as S, hand as H
smooth = lambda t: (lambda x: x * x * (3 - 2 * x))(np.clip(t, 0, 1))
CH = {"palm": 0, "back": 0, "thumb": 1, "index": 2, "middle": 3, "ring": 4, "pinky": 5}


def coords(P, N, ch):
    """Coordinates on the hand. ch: 0 palm and back, 1 thumb, 2..5 fingers. Returns dict: f = finger number, t = mm along it from the knuckle, a = angle around it in degrees (0 = back, + = toward the little finger), s = mm around it, r = its radius there, u v = mm from its middle line, across and up, x y z = hand space, ny = how much the skin looks up."""
    B = {n: m for n, _, m in R.bones()}; n = len(P); o = dict(f=ch.copy(), t=np.full(n, -99.0), a=np.zeros(n), r=np.full(n, 12.0), x=P[:, 0], y=P[:, 1], z=P[:, 2], ny=N[:, 1], nx=N[:, 0], L=np.zeros((n, 3)), u=np.zeros(n), v=np.full(n, 99.0))
    for k, f in enumerate(["thumb"] + R.FINGERS):
        d = R.THUMB if f == "thumb" else R.FINGER[f]; L = d["len"]; M = [B[f"{f}_0{i + 1}"] for i in range(3)]
        base = M[0].copy() if f == "thumb" else R.xf(R.rot((0, 1, 0), -d["spread"]), d["at"])
        # points of the palm belong to the finger whose line is nearest, for the knuckle guard and the creases
        sel = ch == k + 1
        if not sel.any(): continue
        p = P[sel]; s = [(p - m[:3, 3]) @ -m[:3, 2] for m in M]; bis = [R.unit(-M[0][:3, 2] - M[1][:3, 2]), R.unit(-M[1][:3, 2] - M[2][:3, 2])]; seg = np.zeros(len(p), int); seg[(p - M[1][:3, 3]) @ bis[0] > 0] = 1; seg[(p - M[2][:3, 3]) @ bis[1] > 0] = 2
        t = np.choose(seg, [np.minimum(s[0], L[0] + 6), L[0] + np.maximum(s[1], -6), L[0] + L[1] + np.maximum(s[2], -6)]); q = np.zeros((len(p), 2)); acc = np.cumsum([0, *L])
        for i in range(3): m = M[i]; e = seg == i; q[e, 0] = (p[e] - m[:3, 3]) @ m[:3, 0]; q[e, 1] = (p[e] - m[:3, 3]) @ m[:3, 1]
        o["t"][sel] = t; o["a"][sel] = np.degrees(np.arctan2(q[:, 0], q[:, 1])); o["r"][sel] = np.interp(t, acc, d["r"]); o["L"][sel] = L; o["u"][sel] = q[:, 0]; o["v"][sel] = q[:, 1]
    o["s"] = np.radians(o["a"]) * o["r"]; return o


def rbox(u, v, hu, hv, r):                 # rounded rectangle around 0, 0
    qu, qv = np.abs(u) - hu + r, np.abs(v) - hv + r; return np.minimum(np.maximum(qu, qv), 0) + np.hypot(np.maximum(qu, 0), np.maximum(qv, 0)) - r
HX = np.array([-42, -26.5, -6, 14, 31.5, 44]); HZ = np.array([-85, -93.5, -97, -91, -80.5, -72])      # line over the four knuckles


def pieces(c):
    """dict name -> signed distance in mm of every sewn-on or cut-out piece."""
    f, t, a, s, r, x, z, ny = c["f"], c["t"], c["a"], c["s"], c["r"], c["x"], c["z"], c["ny"]; palm = f == 0; fin = f >= 2; th = f == 1; L0, L1 = c["L"][:, 0], c["L"][:, 1]; far = np.full(len(t), 99.0); o = {}
    # guard over the knuckles; its points on the fingers are found through hand space as well, so it runs over the webs without a break
    zc = np.interp(x, HX, HZ); up = smooth((ny + .02) / .25); o["guard"] = np.where(palm | (fin & (t < 26)), np.maximum(rbox(x - 2.0, z - zc + 1.0, 37.5, 12.5, 6.0), (.10 - ny) * 40), far)
    # pads on the back of the fingers and of the thumb
    o["pad1"] = np.where(fin, rbox(s, t - (L0 * .5 + 12.0), r * .92, np.maximum(L0 * .5 - 17.5, 5), 4.0), far); o["pad2"] = np.where(fin, rbox(s, t - (L0 + L1 * .52), r * .84, np.maximum(L1 * .5 - 6.5, 4), 3.2), far)
    o["padt"] = np.where(th, rbox(s, t - (L0 + 16.5), r * .80, 9.5, 4.0), far)
    # leather: palm, inner side of the fingers, tips, saddle between thumb and index finger
    edge = np.where(x > 0, .28 + .05 * np.sin(z * .06), .20); lp = (ny + edge) * 24; lp = np.where(z > -2, np.maximum(lp, z + 2), lp); lf = (104 + 6 * np.cos(t * .11) - np.abs(a)) * np.pi / 180 * r; tip = L0 + L1 + 5.5 - t + (np.abs(a) / 90) ** 2 * 2.0
    o["leather"] = np.where(palm, lp, np.where(fin, np.minimum(lf, tip), np.minimum((80 - np.abs(a + 12)) * np.pi / 180 * r * -1 + 0, L0 + L1 + 7.5 - t)))
    o["tip"] = np.where(fin | th, tip, far)
    # the seam that closes the end of a finger: along both sides and over the tip; below it a second layer on the pad, where one touches things
    end = t - (L0 + L1); o["cap"] = np.where((fin | th) & (end > 1), np.abs(c["v"] + 1.8) + np.maximum(6.0 - end, 0) * .6, far); o["touch"] = np.where((fin | th) & (end > -4), np.maximum(rbox(c["u"], end - 13.0, 5.6, 9.5, 4.6), (c["v"] + 4.2) * 1.5), far)
    # second layer where hands rub: ball of the thumb to the web, heel of the hand, below the fingers
    pd = -(x + 21) * .82 - (z + 58) * .57; o["patch"] = np.where(palm, np.maximum(rbox((x - 17.0) + (z + 45) * .12, z + 44, 13.5, 30.0, 10.0), (ny + .35) * 40), far)
    o["saddle"] = np.where(palm | (th & (t < 40)), np.maximum(np.hypot(x + 36.0, (z + 62.0)) - 24.5, np.abs(c["y"] + 8) - 15), far)
    # strap across the wrist, closed on the back, with a pull tab at the thumb side; hem of the cuff
    o["strap"] = np.where(palm & (z > -8), rbox(z - 14.5, 0 * z, 9.8, 1e3, 1.5), far); o["tab"] = np.where(palm & (z > -8), np.maximum(rbox(z - 14.5, x + 12.0, 8.3, 15.5, 3.0), (.35 - ny) * 40), far); o["hem"] = np.where(palm, 33.0 - z, far)
    return o


def relief(c, o=None):
    """Height of the sewn pieces above the hand in mm: only what is large enough for the game mesh as well."""
    o = o or pieces(c); f, t, x, z = c["f"], c["t"], c["x"], c["z"]; bump = lambda d, h, w: h * smooth(-d / w)
    hump = np.zeros(len(t)); at = np.array([R.FINGER[k]["at"][0] for k in R.FINGERS]); w = np.array([10.0, 10.2, 9.6, 8.4])
    for a, k in zip(at, w): hump = np.maximum(hump, np.exp(-((x - a) / (k * .82)) ** 4))
    h = bump(o["guard"], 1.3, 2.5) + bump(o["guard"] + 1.5, 2.1, 5.0) * hump
    ribs = .5 + .5 * np.cos((t - c["L"][:, 0] * .5 - 12) * 2 * np.pi / 7.6); h += bump(o["pad1"], .8 + .75 * ribs, 2.6); h += bump(o["pad2"], .75 + .55 * (.5 + .5 * np.cos((t - c["L"][:, 0] - c["L"][:, 1] * .52) * 2 * np.pi / 6.4)), 2.2); h += bump(o["padt"], 1.35, 3.0)
    h += bump(o["patch"], .55, 1.6) + bump(o["saddle"], .5, 1.6) + bump(o["strap"], 1.7, 1.2) + bump(o["tab"], 1.0, 1.0) + bump(o["hem"], .9, 2.0)
    return h


def hand():
    """The game mesh of the glove with the raised pieces."""
    h = H.build(); P, Q, C = h["P"], h["Q"], h["C"]; N = H.normals(P, Q); ch = np.zeros(len(P), int)
    for c, q in zip(C, Q): ch[q] = np.maximum(ch[q], CH[str(c)])
    acc = np.zeros(len(P)); rng = np.random.default_rng(1); off = [np.zeros(3)] + [v / np.linalg.norm(v) * 1.6 for v in rng.normal(size=(8, 3))]        # average over a small spot: the mesh is coarser than the pieces
    for v in off: acc += relief(coords(P + v, N, ch))
    h["P"] = P + N * (acc / len(off))[:, None]; h["ch"] = ch; return h


def unwrap(P, Q, C):
    """Texture coordinates (triangles, 3, 2), triangles = quads split 0 1 2, 0 2 3."""
    import xatlas
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(np.uint32); at = xatlas.Atlas(); at.add_mesh(P.astype(np.float32), T); co = xatlas.ChartOptions(); co.max_cost = 5.0; co.normal_deviation_weight = 1.2; co.roundness_weight = .01; co.straightness_weight = 4.0; co.normal_seam_weight = 1.0; co.max_iterations = 3
    po = xatlas.PackOptions(); po.resolution = 2048; po.padding = 7; po.bilinear = True; po.create_image = False; at.generate(co, po); vm, idx, uv = at[0]
    print(f"glove unwrap: {at.chart_count} charts, filled {at.utilization * 100:.0f} %, size {at.width} x {at.height}"); return uv[idx].astype(float)      # per triangle corner


def vertex_info(P, N, C):
    """Rough ambient occlusion and wear per point, for the vertex colors."""
    rng = np.random.default_rng(3); d = rng.normal(size=(48, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); occ = np.zeros(len(P)); tot = np.zeros(len(P))
    for v in d:
        w = np.maximum(N @ v, 0); q = np.full(len(P), 1.0)
        for r in (4, 9, 18, 34): q = np.minimum(q, np.clip((S.field(P + N * 1.5 + v * r) + 1.0) / (r * .55), 0, 1))
        occ += w * q; tot += w
    ao = occ / tot; return np.clip(ao, 0, 1), np.clip(1.2 - ao, 0, 1) * 0
