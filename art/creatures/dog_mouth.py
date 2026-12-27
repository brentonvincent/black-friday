"""Attack dog, step 4: everything the sculpt cannot give - gums, 42 teeth, tongue, palate, throat, the lining of the lips, eyeballs, claws and strings of drool.
  dog_mouth.py <work folder>     in: skin.npz, dog_high.npz   out: mouth.npz (v, f, uv per corner, w, zone per face, zones, mat per face)
Positions are in the rest pose (jaw 16 degrees open). Texture space: one 1024 atlas, see ATLAS."""
import os, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog_rig as R
from dog_retopo import loops
from dog_sculpt import EYE, EYE_R
from sdf_lib import ss
from texkit import Bvh
ZONES = ["tooth", "gum_u", "gum_l", "palate", "tongue", "lining", "throat", "eye", "claw", "drool"]
ATLAS = {"tooth": (0, 0, .5, .25), "lining": (.5, 0, .75, .25), "eye": (.75, 0, 1, .25), "gum_u": (0, .25, .8, .40), "gum_l": (0, .40, .8, .55), "claw": (.8, .25, 1, .55), "palate": (0, .55, .42, 1), "tongue": (.42, .55, .86, 1), "throat": (.86, .55, 1, .78), "drool": (.86, .78, 1, 1)}      # u0, v0, u1, v1
B = R.NAMES; ix = B.index; unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
# tooth rows, right side: center of the tooth, height, length along the jaw, width, lean of the tip (forward +), kind, tilt outwards
UP = [((.0021, .5338), .0052, .0040, .0036, .10, "i", 0), ((.0063, .5325), .0058, .0044, .0038, .10, "i", .05), ((.0102, .5280), .0082, .0052, .0046, .05, "i", .15), ((.0146, .5095), .0190, .0094, .0070, -.20, "c", .16), ((.0168, .4985), .0036, .0050, .0036, 0, "p", .05), ((.0183, .4895), .0056, .0088, .0040, 0, "p", .05), ((.0201, .4785), .0064, .0100, .0044, 0, "p", .05), ((.0222, .4640), .0094, .0150, .0064, 0, "m", .06), ((.0226, .4500), .0052, .0100, .0080, 0, "m", 0)]
LO = [((.0017, .5100), .0046, .0034, .0032, .12, "i", 0), ((.0050, .5092), .0050, .0038, .0034, .12, "i", .05), ((.0080, .5068), .0060, .0042, .0038, .05, "i", .15), ((.0112, .5015), .0158, .0084, .0064, .12, "c", .20), ((.0122, .4930), .0026, .0040, .0030, 0, "p", 0), ((.0128, .4865), .0050, .0080, .0036, 0, "p", 0), ((.0136, .4765), .0058, .0092, .0040, 0, "p", 0), ((.0145, .4660), .0064, .0100, .0044, 0, "p", 0), ((.0160, .4525), .0088, .0158, .0058, 0, "m", 0), ((.0176, .4400), .0036, .0070, .0052, 0, "m", 0)]
UP_LINE = np.array([(0, .5342, .6428), (.0063, .5322, .6430), (.0104, .5272, .6440), (.0146, .5110, .6462), (.0170, .4980, .6478), (.0186, .4880, .6484), (.0204, .4770, .6476), (.0224, .4630, .6446), (.0228, .4500, .6400), (.0222, .4380, .6330)])      # crest of the upper gum
LO_LINE = np.array([(0, .5096, .5868), (.0050, .5088, .5870), (.0082, .5062, .5878), (.0112, .5008, .5898), (.0122, .4925, .5925), (.0130, .4820, .5968), (.0140, .4690, .6030), (.0156, .4550, .6080), (.0172, .4420, .6126), (.0186, .4320, .6165)])


class Parts:
    def __init__(s): s.v, s.f, s.uv, s.w, s.z = [], [], [], [], []; s.n = 0
    def add(s, v, f, uv, w, zone):
        """uv: per vertex in 0..1 of the zone's field, or per corner. w: {bone: share per vertex} or array."""
        v = np.asarray(v, float); f = np.asarray(f, int); f = np.concatenate([f, f[:, -1:]], 1) if f.shape[1] == 3 else f; u0, v0, u1, v1 = ATLAS[zone]; m = .004; uv = np.asarray(uv, float); uv = uv if uv.ndim == 3 else uv[f]; uv = np.stack([u0 + m + uv[..., 0] * (u1 - u0 - 2 * m), v0 + m + uv[..., 1] * (v1 - v0 - 2 * m)], -1)
        if isinstance(w, dict): W = np.zeros((len(v), len(B))); [W.__setitem__((slice(None), ix(k)), x) for k, x in w.items()]; w = W
        s.v.append(v); s.f.append(f + s.n); s.uv.append(uv); s.w.append(np.asarray(w, float)); s.z.append(np.full(len(f), ZONES.index(zone))); s.n += len(v)
    def both(s, v, f, uv, w, zone):
        """Right side and its mirror image; w as a function of the side letter."""
        s.add(v, f, uv, w("r"), zone); f = np.asarray(f, int); uv = np.asarray(uv, float); uv = uv if uv.ndim == 3 else uv[f]; s.add(np.asarray(v, float) * [-1, 1, 1], f[:, ::-1], uv[:, ::-1], w("l"), zone)
    def done(s): return dict(v=np.concatenate(s.v), f=np.concatenate(s.f), uv=np.concatenate(s.uv).astype(np.float32), w=np.concatenate(s.w).astype(np.float32), zone=np.concatenate(s.z))


def grid(P, closed=False):
    """P: rows x columns x 3 -> vertices, quads, uv per corner (u along the columns)."""
    r, c = P.shape[:2]; f, uv = [], []
    for i in range(r - 1):
        for j in range(c if closed else c - 1): k = (j + 1) % c; f.append((i * c + j, i * c + k, (i + 1) * c + k, (i + 1) * c + j)); d = c if closed else c - 1; uv.append([(j / d, i / (r - 1)), ((j + 1) / d, i / (r - 1)), ((j + 1) / d, (i + 1) / (r - 1)), (j / d, (i + 1) / (r - 1))])
    return P.reshape(-1, 3), np.array(f), np.array(uv)


def arch(line, n):
    """Even samples along the whole U, from the right end to the left one; also the outward direction in the xy plane."""
    p = np.concatenate([line[::-1], line[1:] * [-1, 1, 1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.linspace(0, s[-1], n); P = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1); t = unit(np.gradient(P, axis=0) * [1, 1, 0]); return P, np.stack([t[:, 1], -t[:, 0], 0 * q], 1) * np.where((P[:, :1] * t[:, 1:2] - (P[:, 1:2] - .47) * t[:, :1]) > 0, 1, -1)


def cusp(base, up, along, out, h, ln, wd, lean, n=8, rings=(0, .45, .80), curve=0.0, root=.0022):
    """One pointed cusp: elliptical base, slightly bulged, tip bent."""
    V = []
    for k, s in enumerate(rings):
        r = np.sqrt(np.clip(1 - s**1.55, 0, 1)) * (1 + .06 * np.sin(np.pi * s)); a = np.arange(n) * 2 * np.pi / n; c = base + up * (h * s - (root if k == 0 else 0)) + along * (lean * h * s + curve * h * s * s); V.append(c + np.outer(np.cos(a) * ln / 2 * r, along) + np.outer(np.sin(a) * wd / 2 * r, out))
    V = np.concatenate(V + [(base + up * h + along * (lean * h + curve * h))[None]]); m = len(rings); f, uv = [], []; flip = np.dot(np.cross(along, out), up) < 0
    for i in range(m - 1):
        for j in range(n): k = (j + 1) % n; f.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j)); uv.append([(j / n, rings[i]), ((j + 1) / n, rings[i]), ((j + 1) / n, rings[i + 1]), (j / n, rings[i + 1])])
    for j in range(n): k = (j + 1) % n; f.append(((m - 1) * n + j, (m - 1) * n + k, m * n, m * n)); uv.append([(j / n, rings[-1]), ((j + 1) / n, rings[-1]), ((j + .5) / n, 1), ((j + .5) / n, 1)])
    f, uv = np.array(f), np.array(uv, float); return V, (f[:, ::-1] if flip else f), (uv[:, ::-1] if flip else uv)


def build(w):
    sk = np.load(os.path.join(w, "skin.npz")); v, f, W = sk["v"].astype(float), sk["f"], sk["w"].astype(float); h = np.load(os.path.join(w, "dog_high.npz")); hv, ht = h["v"].astype(float), h["t"]; k = (hv[ht][:, :, 1].min(1) > .36) | (hv[ht][:, :, 2].max(1) < .10); T = Bvh(hv, ht[k]); P = Parts(); rng = np.random.default_rng(7); Z = np.array([0, 0, 1.0])
    # ---- teeth
    slot = 0
    for rows, line, sgn, bone in ((UP, UP_LINE, -1, "head"), (LO, LO_LINE, 1, "jaw")):
        S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line[:, :2], axis=0), axis=1))]
        for (px, py), ht_, ln, wd, lean, kind, tilt in rows:
            d = np.linalg.norm(line[:, None, :2] + (np.roll(line, -1, 0) - line)[:, None, :2] * np.linspace(0, 1, 20)[None, :, None] - np.array([px, py]), axis=2)[:-1]; i, j = np.unravel_index(d.argmin(), d.shape); a = line[i] + (line[i + 1] - line[i]) * j / 19; t = unit((line[i] - line[i + 1]) * [1, 1, 0]); out = np.array([-t[1], t[0], 0]); out *= 1 if out[0] * px + out[1] * (py - .47) > 0 else -1; b = np.array([px, py, a[2]]); up = unit(Z * sgn + out * tilt)
            if bone == "jaw": up = unit(up + np.array([0, -.28, 0]))                                       # the lower jaw is open: its teeth lean back with it
            parts = [(0, 1.0, 1.0, 1.0)] if kind in "ic" or ht_ < .004 else [(-.02, 1.0, .74, 1), (.36, .52, .42, .85), (-.36, .50, .42, .85)] if kind == "p" else [(.17, 1.0, .56, 1), (-.22, .74, .56, 1), (.42, .42, .3, .8)]
            for off, hk, lk, wk in parts:
                q = cusp(b + t * off * ln, up, t, out, ht_ * hk, ln * lk, wd * wk, lean, 8 if kind == "c" else 6 if hk > .7 else 5, (0, .36, .72) if kind == "c" else (0, .55) if hk > .7 else (0,), -.16 if kind == "c" else 0); uv = q[2].copy(); u0 = (slot % 8) / 8; uv[..., 0] = u0 + uv[..., 0] / 8.2; uv[..., 1] = uv[..., 1] * .46 + (.52 if kind == "c" else .02); P.both(q[0], q[1], uv, lambda s: {bone: 1.0}, "tooth"); slot += 1
    # ---- gums: a ridge along each row, with small bulges at the roots
    def ridge(line, sgn, bone, zone, n=31, inner=.0072, deep=.0070):
        c, o = arch(line, n); rows = P0 = []; teeth = UP if sgn < 0 else LO; xy = np.array([[(r[0][0] * k, r[0][1]) for k in (1, -1)] for r in teeth]).reshape(-1, 2); bulge = np.exp(-(np.linalg.norm(c[:, None, :2] - xy[None], axis=2).min(1) / .0024)**2) * .0007
        prof = [(.0040, -deep), (.0040, -.0024), (.0022, .0004), (-.0018, .0004), (-.0042, -.0032), (-inner, -deep * .9)]; room = np.min([np.where(np.isfinite(q), q, .02) for q in (T.cast(c + Z * sgn * b, o, .03)[0] for b in (-deep, -.004, -.001))], 0) - .0012; room = np.clip(np.minimum(room, np.minimum(np.roll(room, 1), np.roll(room, -1))), .0006, .01)
        G = np.stack([c + o * np.minimum(a + bulge * (a > 0), room)[:, None] + Z * sgn * b for a, b in [(np.full(n, a), b) for a, b in prof]], 0); V, F, U = grid(G); F, U = (F, U) if sgn < 0 else (F[:, ::-1], U[:, ::-1]); P.add(V, F, U, {bone: 1.0}, zone); return G
    gu, gl = ridge(UP_LINE, -1, "head", "gum_u"), ridge(LO_LINE, 1, "jaw", "gum_l", inner=.0062)
    # ---- palate and the floor of the mouth
    def bridge(edge, lift, bone, zone, nr, nc=9, v01=(0, 1)):
        n = edge.shape[0]; half = n // 2; rows = []
        for i in np.linspace(0, half - 1, nr).astype(int): a, b = edge[i], edge[n - 1 - i]; s = np.linspace(0, 1, nc)[:, None]; rows.append(a * (1 - s) + b * s + Z * lift * np.sin(np.pi * s) ** .8 * min(1, np.linalg.norm(a - b) / .018))
        V, F, U = grid(np.array(rows)); U = U.copy(); U[..., 1] = v01[0] + U[..., 1] * (v01[1] - v01[0]); n_ = np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]])[2]; good = (n_ < 0) == (lift > 0); P.add(V, F if good else F[:, ::-1], U if good else U[:, ::-1], {bone: 1.0}, zone); return np.array(rows)
    pal = bridge(gu[-1], .0052, "head", "palate", 9, 7); flo = bridge(gl[-1], -.0030, "jaw", "lining", 6, 5, v01=(.62, .98))
    # ---- tongue: flat, hollowed along the middle, tip over the front teeth
    c = np.array([(0, .408, .6035), (0, .424, .6070), (0, .440, .6085), (0, .456, .6070), (0, .472, .6030), (0, .486, .5985), (0, .498, .5955), (0, .5075, .5935), (0, .5135, .5915)]); hw = np.array([.0125, .0145, .0150, .0142, .0128, .0118, .0106, .0082, .0040]); th = np.array([.0110, .0110, .0100, .0088, .0076, .0066, .0056, .0044, .0024]); m = 10; ang = np.arange(m) * 2 * np.pi / m; rows = []
    for p, a, b, y_ in zip(c, hw, th, c[:, 1]): cx, sx = np.cos(ang), np.sin(ang); top = np.maximum(sx, 0); rows.append(np.stack([np.sign(cx) * np.abs(cx)**.8 * a, 0 * cx, sx * b * .5 - top * b * .42 * np.exp(-(cx / .42)**2) + .0022 * np.abs(cx)**3 * (sx >= -1e-9)], 1) + p)
    V, F, U = grid(np.array(rows), closed=True); n0 = len(V); V = np.concatenate([V, [[0, .5160, .5908]]]); F = np.concatenate([F, [((len(c) - 1) * m + j, (len(c) - 1) * m + (j + 1) % m, n0, n0) for j in range(m)]]); U = np.concatenate([U, [[(j / m, 1), ((j + 1) / m, 1), ((j + .5) / m, 1), ((j + .5) / m, 1)] for j in range(m)]]); y = V[:, 1]; a, b = ss(y, .418, .440), ss(y, .455, .482); P.add(V, F[:, ::-1], U[:, ::-1], {"jaw": 1 - a, "tongue_01": a * (1 - b), "tongue_02": a * b}, "tongue")
    # ---- lining between the rim of the lips and the gums, then the cheeks and the throat
    rim = max(loops(f[~sk["hide"]] if False else f), key=len); rp = v[rim]; rw = W[rim]; jaw = rw[:, ix("jaw")] > .5; ou, ol = gu[0], gl[0]; tgt = np.zeros_like(rp); wt = np.zeros_like(rw); back = rp[:, 1] < .4405
    for i, p in enumerate(rp):
        E = ol if jaw[i] else ou; j = np.linalg.norm((E - p) * [1, 1, .3], axis=1).argmin(); tgt[i] = E[j] + Z * (.0006 if jaw[i] else -.0006); wt[i, ix("jaw" if jaw[i] else "head")] = 1
    ch = np.exp(-((rp[:, 1] - .4215) / .0125)**2); cheek = np.stack([np.sign(rp[:, 0]) * .0235, np.full(len(rp), .4080), .6210 + (rp[:, 2] - .6195) * 1.15], 1); tgt = tgt * (1 - ch[:, None]) + cheek * ch[:, None]; midw = np.zeros(len(B)); midw[ix("head")] = midw[ix("jaw")] = .5; wt = wt * (1 - ch[:, None]) + midw * ch[:, None]
    n = len(rim); c1 = rp * .5 + tgt * .5 + np.stack([np.sign(rp[:, 0]) * .0010 * (np.abs(rp[:, 0]) > .004), 0 * ch, np.where(jaw, -.0022, .0022) * (1 - ch)], 1); V = np.concatenate([rp, c1, tgt]); F = np.array([((i + 1) % n, i, r * n + n + i, r * n + n + (i + 1) % n) if r == 0 else (n + (i + 1) % n, n + i, 2 * n + i, 2 * n + (i + 1) % n) for r in range(2) for i in range(n)]); U = np.array([[((i + 1) / n, r / 2 * .6), (i / n, r / 2 * .6), (i / n, (r + 1) / 2 * .6), ((i + 1) / n, (r + 1) / 2 * .6)] for r in range(2) for i in range(n)]); P.add(V, F, U, np.concatenate([rw, (rw + wt) / 2, wt]), "lining")
    # the throat: a dark funnel behind it all
    a = np.linspace(0, 2 * np.pi, 13)[:-1]; ring = lambda y_, rx, rz, z0: np.stack([np.cos(a) * rx, np.full(12, y_), z0 + np.sin(a) * rz], 1); G = np.array([ring(.436, .0265, .0235, .6235), ring(.420, .0262, .0215, .6190), ring(.404, .0190, .0150, .6130), ring(.388, .0090, .0070, .6060), ring(.380, .0005, .0005, .602)]); V, F, U = grid(G, closed=True); nrm = np.cross(V[F[15, 1]] - V[F[15, 0]], V[F[15, 2]] - V[F[15, 0]]); inward = nrm @ (np.array([0, .41, .615]) - V[F[15]].mean(0)) > 0; lo = ss(V[:, 2], .640, .600) * ss(V[:, 1], .385, .420); P.add(V, F if inward else F[:, ::-1], U if inward else U[:, ::-1], {"head": 1 - lo, "jaw": lo}, "throat")
    # ---- drool: thin strings from the lips and between the back teeth
    for x0, y0, z0, ln, r, bone in ((.0040, .5205, .5700, .0125, .00062, "jaw"), (-.0075, .5170, .5690, .0080, .00055, "jaw"), (.0262, .4830, .6500, .0100, .00055, "head"), (-.0270, .4760, .6490, .0120, .00055, "head")):
        rows = [np.stack([np.cos(b_) * q, np.sin(b_) * q, 0 * b_], 1) + (x0 + .0008 * np.sin(s_ * 4 + x0 * 900) * s_, y0 - .0015 * s_, z0 - ln * s_) for s_, q in ((0, r * 2.6), (.30, r * .9), (.68, r * 1.1), (.88, r * 1.9), (1, r * .5)) for b_ in [np.arange(4) * np.pi * .5]]; V, F, U = grid(np.array(rows), closed=True); P.add(V, F[:, ::-1], U[:, ::-1], {bone: 1.0}, "drool")
    # ---- eyeballs: front cap, iris in the middle of the texture field
    g = unit(np.array([.47, .88, .035])); s1 = unit(np.cross(g, Z)); u1 = np.cross(s1, g); n = 12; an = np.radians([16, 38, 60, 84]); V, U = [EYE + g * (EYE_R + .0004)], [(.5, .5)]
    for q in an:
        for j in range(n): t = 2 * np.pi * j / n; d = np.cos(t) * s1 + np.sin(t) * u1; V.append(EYE + (g * np.cos(q) + d * np.sin(q)) * (EYE_R + .0004 * max(0, 1 - q / .5))); U.append((.5 + .5 * np.cos(t) * q / an[-1], .5 + .5 * np.sin(t) * q / an[-1]))
    F = [(0, 1 + j, 1 + (j + 1) % n, 1 + (j + 1) % n) for j in range(n)] + [(1 + r * n + j, 1 + (r + 1) * n + j, 1 + (r + 1) * n + (j + 1) % n, 1 + r * n + (j + 1) % n) for r in range(len(an) - 1) for j in range(n)]; V, F, U = np.array(V), np.array(F), np.array(U); nn = np.cross(V[F[0, 1]] - V[0], V[F[0, 2]] - V[0]) @ g; F = F if nn > 0 else F[:, ::-1]; P.both(V, F, U, lambda s: {"head": 1.0}, "eye")
    # ---- claws
    for xs, y0, y1, zc, ln, bone in (((.1085, .0890, .0675, .0535), .30, 1, .0125, .0125, "fingers"), ((.1105, .0935, .0760, .0600), -.21, 1, .0115, .0100, "toe")):
        for x0 in xs:
            t, i, _, _ = T.cast(np.array([[x0, y0, zc]]), np.array([[0, -1.0, 0]]), .12); hit = np.array([x0, y0 - (t[0] if np.isfinite(t[0]) else .05), zc]); sd = (x0 - .080) * 5; ax = unit(np.array([sd, 1, -.10])); base = hit - ax * .0045; rows = []
            for s, r in ((0, .0030), (.45, .0026), (1, .0003)): q = base + ax * ln * s * 1.15 + Z * (.0028 * np.sin(s * 2.0) - .0088 * s * s); sdv = unit(np.cross(ax, Z)); uv_ = np.cross(sdv, ax); b_ = np.arange(5) * np.pi * .4; rows.append(q + np.outer(np.cos(b_) * r * .78, sdv) + np.outer(np.sin(b_) * r * 1.15, uv_))
            V, F, U = grid(np.array(rows), closed=True); c_ = V.mean(0); nn = np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 3]] - V[F[0, 0]]) @ (V[F[0]].mean(0) - V[:5].mean(0)); ok = nn > 0; V[:, 2] = np.maximum(V[:, 2], .0008); P.both(V, F if ok else F[:, ::-1], U if ok else U[:, ::-1], lambda s, b=bone: {f"{b}_{s}": 1.0}, "claw")
    d = P.done(); np.savez(os.path.join(w, "mouth.npz"), zones=np.array(ZONES), **d); nt = sum(2 if len(set(q)) == 4 else 1 for q in d["f"].tolist()); print("[mouth]", len(d["v"]), "vertices", nt, "tris", {z: int((d["zone"] == i).sum()) for i, z in enumerate(ZONES)})


if __name__ == "__main__": build(sys.argv[1])
